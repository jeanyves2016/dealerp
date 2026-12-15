import json
import uuid
from urllib.parse import urlparse

import frappe
import requests


TAX_CODES = {"TVA", "TVAB", "TVAC", "TVAD"}

PAYMENT_MAP = {
    "Espèces": "cash",
    "Carte de crédit": "card",
    "Chèque": "check",
    "Mobile money": "mobile-money",
    "Virement": "transfer",
}




def _require_fne_access():
    """Réserve les opérations FNE aux administrateurs et responsables comptables."""
    if frappe.session.user == "Guest":
        frappe.throw("Authentification requise.", frappe.PermissionError)

    allowed_roles = {"System Manager", "Accounts Manager"}
    if not allowed_roles.intersection(set(frappe.get_roles())):
        frappe.throw(
            "Permission insuffisante pour les opérations FNE.",
            frappe.PermissionError
        )


def _post_sign(c, payload, label):
    """Transport FNE commun, sans journaliser la clé API."""
    request_id = uuid.uuid4().hex[:12]
    endpoint = c["url"] + "/external/invoices/sign"

    try:
        return requests.post(
            endpoint,
            json=payload,
            headers={
                "Authorization": "Bearer " + c["key"],
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=(10, 45),
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        frappe.log_error(
            title="FNE connexion - " + label,
            message=(
                "request_id=" + request_id
                + " endpoint=" + endpoint
                + " erreur=" + type(exc).__name__
                + " " + str(exc)[:300]
            ),
        )
        frappe.throw(
            "Échec de connexion à l'API FNE. Consultez le journal d'erreurs."
        )


def _safe_password(doc, fieldname):
    try:
        return doc.get_password(fieldname) or ""
    except Exception:
        return ""


def _config():
    if frappe.db.exists("DocType", "FNE Settings"):
        settings = frappe.get_single("FNE Settings")
        environment = (settings.active_environment or "TEST").upper()

        if environment == "PRODUCTION":
            return {
                "url": (settings.production_url or "").strip().rstrip("/"),
                "environment": "production",
                "key": _safe_password(settings, "production_api_key"),
                "ncc": settings.production_ncc or "",
                "establishment": settings.production_establishment or "",
                "pos": settings.production_point_of_sale or "",
                "enabled": bool(settings.production_enabled),
            }

        return {
            "url": (settings.test_url or "").strip().rstrip("/"),
            "environment": "test",
            "key": _safe_password(settings, "test_api_key"),
            "ncc": settings.test_ncc or "",
            "establishment": settings.test_establishment or "",
            "pos": settings.test_point_of_sale or "",
            "enabled": bool(settings.test_enabled),
        }

    # Compatibilité de secours avant installation du DocType.
    cfg = frappe.get_site_config()
    return {
        "url": (cfg.get("fne_api_url") or cfg.get("fne_url") or "").strip().rstrip("/"),
        "environment": cfg.get("fne_api_environment") or cfg.get("fne_environment") or "test",
        "key": cfg.get("fne_api_key") or "",
        "ncc": cfg.get("fne_ncc") or "",
        "establishment": cfg.get("fne_establishment") or "",
        "pos": cfg.get("fne_point_of_sale") or "",
        "enabled": bool(cfg.get("fne_sending_enabled")),
    }


@frappe.whitelist(methods=["GET", "POST"])
def get_configuration_status():
    if frappe.session.user != "Administrator":
        _require_fne_access()
    if not frappe.has_permission("Sales Invoice", "read"):
        frappe.throw("Permission insuffisante.")

    c = _config()
    p = urlparse(c["url"]) if c["url"] else None

    url_is_test_endpoint = bool(
        p and p.scheme == "http" and p.netloc == "54.247.95.108"
    )

    ready_to_send = bool(
        c["environment"] == "test"
        and c["enabled"]
        and c["url"]
        and c["key"]
        and c["ncc"]
        and c["establishment"]
        and c["pos"]
        and url_is_test_endpoint
    )

    if ready_to_send:
        message = (
            "Configuration TEST complète. Endpoint reconnu. "
            "Ce diagnostic n'a effectué aucun envoi."
        )
    elif c["environment"] != "test":
        message = "Envoi bloqué : seul l'environnement TEST est autorisé."
    elif not c["enabled"]:
        message = "Envoi désactivé dans la configuration FNE."
    else:
        message = "Configuration TEST incomplète ou endpoint non reconnu."

    return {
        "environment": c["environment"],
        "url_configured": bool(c["url"]),
        "https_enabled": bool(p and p.scheme == "https"),
        "api_key_configured": bool(c["key"]),
        "fne_ncc_configured": bool(c["ncc"]),
        "establishment_configured": bool(c["establishment"]),
        "point_of_sale_configured": bool(c["pos"]),
        "sending_enabled": bool(c["enabled"]),
        "test_sending_enabled": bool(
            c["enabled"] and c["environment"] == "test"
        ),
        "url_is_test_endpoint": url_is_test_endpoint,
        "ready_to_send": ready_to_send,
        "message": message,
    }


def _build_payload(doc, c):
    errors = []

    if doc.docstatus != 1:
        errors.append("La facture ERPNext doit être soumise avant certification FNE.")

    if not c["url"] or not c["key"]:
        errors.append("URL FNE ou clé API absente.")
    if c["environment"] != "test":
        errors.append("Envoi refusé : cet appel est réservé à l'environnement de test.")
    if not c["enabled"]:
        errors.append("Envoi désactivé dans la configuration du site.")
    if not c["ncc"]:
        errors.append("NCC FNE de l'entreprise non configuré.")
    if not c["establishment"]:
        errors.append("Établissement FNE non configuré.")
    if not c["pos"]:
        errors.append("Point de vente FNE non configuré.")

    customer = frappe.get_doc("Customer", doc.customer)
    contact = (
        frappe.get_doc("Contact", doc.contact_person)
        if getattr(doc, "contact_person", None)
        else None
    )
    phone = (
        getattr(doc, "contact_mobile", None)
        or getattr(doc, "contact_phone", None)
        or (getattr(contact, "mobile_no", None) if contact else None)
        or (getattr(contact, "phone", None) if contact else None)
        or getattr(customer, "mobile_no", None)
        or getattr(customer, "phone", None)
    )
    email = (
        getattr(doc, "contact_email", None)
        or getattr(customer, "email_id", None)
    )
    client_ncc = getattr(customer, "tax_id", None)

    if not phone:
        errors.append("Téléphone du client manquant.")
    if not email:
        errors.append("E-mail du client manquant.")

    payment_mode = getattr(doc, "fne_payment_method", None)
    if not payment_mode:
        payment_mode = getattr(doc, "mode_of_payment", None)
    if not payment_mode and getattr(doc, "payments", None):
        modes = {p.mode_of_payment for p in doc.payments if p.mode_of_payment}
        if len(modes) == 1:
            payment_mode = next(iter(modes))

    payment_method = PAYMENT_MAP.get(payment_mode)
    if not payment_method:
        errors.append("Mode de paiement absent ou non pris en charge.")

    template = "B2B" if client_ncc else "B2C"
    if template == "B2B" and not client_ncc:
        errors.append("NCC du client requis pour une facture B2B.")

    items = []
    for row in doc.items:
        tax_codes = []
        code = (getattr(row, "fne_tax_code", None) or "").strip().upper()

        if code not in TAX_CODES:
            errors.append(
                f"Ligne {row.idx} ({row.item_code}) : code fiscal FNE absent ou invalide."
            )
        else:
            tax_codes.append(code)

        if not row.item_name and not row.description:
            errors.append(f"Ligne {row.idx} : description obligatoire manquante.")

        items.append({
            "reference": row.item_code,
            "description": row.description or row.item_name or "",
            "quantity": row.qty,
            "amount": row.rate,
            "measurementUnit": row.uom or "Unité",
            "taxes": tax_codes,
        })

    discount_percent = float(doc.additional_discount_percentage or 0)

    if doc.discount_amount and not discount_percent:
        if doc.apply_discount_on != "Net Total":
            errors.append(
                "Remise en montant : base de calcul non prise en charge."
            )
        elif not doc.total or float(doc.total) <= 0:
            errors.append("Impossible de calculer le pourcentage de remise.")
        elif float(doc.discount_amount) > float(doc.total):
            errors.append("La remise dépasse le total HT de la facture.")
        else:
            discount_percent = round(
                float(doc.discount_amount) / float(doc.total) * 100, 6
            )

    if not items:
        errors.append("La facture ne contient aucune ligne.")

    if errors:
        return None, errors

    payload = {
        "invoiceType": "sale",
        "paymentMethod": payment_method,
        "template": template,
        "isRne": False,
        "clientCompanyName": customer.customer_name,
        "clientPhone": phone,
        "clientEmail": email,
        "pointOfSale": c["pos"],
        "establishment": c["establishment"],
        "items": items,
    }

    if client_ncc and template == "B2B":
        payload["clientNcc"] = client_ncc

    if discount_percent:
        payload["discount"] = discount_percent

    return payload, []



def _store_fne_result(invoice_name, status, body, reference=None, token=None):
    values = {
        "custom_fne_status": status,
        "custom_fne_response": frappe.as_json(body)[:60000],
    }
    if reference is not None:
        values["custom_fne_reference"] = reference
    if token is not None:
        values["custom_fne_token"] = token
    frappe.db.set_value("Sales Invoice", invoice_name, values)


def _validate_fne_success(body, c):
    if not isinstance(body, dict):
        return False, "Réponse FNE non structurée.", None, None

    invoice = body.get("invoice")
    if not isinstance(invoice, dict):
        return False, "Objet invoice absent de la réponse FNE.", None, None

    reference = str(body.get("reference") or "").strip()
    token = str(body.get("token") or "").strip()
    fne_id = str(invoice.get("id") or "").strip()
    returned_ncc = str(body.get("ncc") or "").strip()
    configured_ncc = str(c.get("ncc") or "").strip()

    if not reference or not token or not fne_id:
        return False, "Référence, token ou identifiant FNE manquant.", None, None

    token_url = urlparse(token)
    if token_url.scheme not in ("http", "https") or not token_url.netloc:
        return False, "Lien de vérification FNE invalide.", None, None

    if not configured_ncc or returned_ncc != configured_ncc:
        return False, "Le NCC retourné ne correspond pas au NCC configuré.", None, None

    invoice_reference = str(invoice.get("reference") or "").strip()
    if invoice_reference and invoice_reference != reference:
        return False, "Incohérence entre les références FNE.", None, None

    return True, "Réponse FNE vérifiée.", reference, token


@frappe.whitelist(methods=["POST"])
def send_test_invoice(invoice_name):
    _require_fne_access()
    if not frappe.has_permission("Sales Invoice", "read"):
        frappe.throw("Permission insuffisante.")

    c = _config()
    parsed = urlparse(c["url"]) if c["url"] else None

    # Barrière stricte : aucun envoi en production.
    if (
        c["environment"] != "test"
        or not parsed
        or parsed.scheme != "http"
        or parsed.netloc != "54.247.95.108"
    ):
        return {
            "sent": False,
            "errors": ["Envoi refusé : URL non reconnue comme endpoint FNE de test."],
        }

    # Verrou SQL : sérialise les tentatives sur une même facture.
    locked_rows = frappe.db.sql(
        """
        SELECT custom_fne_status
        FROM `tabSales Invoice`
        WHERE name = %s
        FOR UPDATE
        """,
        (invoice_name,),
        as_dict=True,
    )

    if not locked_rows:
        frappe.throw("Facture introuvable.")

    doc = frappe.get_doc("Sales Invoice", invoice_name)
    doc.check_permission("read")

    current_status = locked_rows[0].get("custom_fne_status")
    if current_status in ("Certifiée", "En attente"):
        return {
            "sent": False,
            "request_sent": False,
            "certification_status": current_status,
            "invoice": invoice_name,
            "errors": [
                "Envoi bloqué : facture déjà certifiée ou en attente de vérification FNE."
            ],
        }

    payload, errors = _build_payload(doc, c)
    if errors:
        return {"sent": False, "invoice": invoice_name, "errors": errors}

    # Marque la tentative avant l'appel externe.
    # Le commit rend ce verrou logique visible aux requêtes concurrentes.
    _store_fne_result(
        invoice_name,
        "En attente",
        {
            "outcome": "request_in_progress",
            "message": "Tentative FNE engagée. Vérification requise avant toute nouvelle tentative.",
        },
    )
    frappe.db.commit()

    try:
        response = _post_sign(c, payload, "facture")
        try:
            body = response.json()
        except ValueError:
            body = {"raw_response": response.text[:2000]}

        status_code = response.status_code

        if status_code in (200, 201):
            valid, reason, reference, token = _validate_fne_success(body, c)

            if valid:
                try:
                    _store_fne_result(
                        invoice_name, "Certifiée", body, reference, token
                    )
                    return {
                        "sent": True,
                        "request_sent": True,
                        "http_success": True,
                        "certification_status": "Certifiée",
                        "http_status": status_code,
                        "invoice": invoice_name,
                        "fne_reference": reference,
                        "fne_response": body,
                    }
                except Exception as save_exc:
                    frappe.log_error(
                        title="FNE : réponse reçue, enregistrement impossible",
                        message=(
                            f"{invoice_name}: {type(save_exc).__name__}: "
                            f"{str(save_exc)[:500]}"
                        ),
                    )
                    return {
                        "sent": True,
                        "request_sent": True,
                        "http_success": True,
                        "certification_status": "unknown",
                        "invoice": invoice_name,
                        "errors": [
                            "La DGI a répondu favorablement, mais l'enregistrement "
                            "ERPNext a échoué. Vérification manuelle obligatoire."
                        ],
                    }

            _store_fne_result(invoice_name, "En attente", body)
            return {
                "sent": True,
                "request_sent": True,
                "http_success": True,
                "certification_status": "En attente",
                "http_status": status_code,
                "invoice": invoice_name,
                "errors": [reason],
                "fne_response": body,
            }

        if status_code >= 400 and status_code < 500:
            _store_fne_result(invoice_name, "Erreur", body)
            frappe.log_error(
                title=f"FNE HTTP {status_code} - test facture",
                message=frappe.as_json({
                    "invoice": invoice_name,
                    "status": status_code,
                    "response": body,
                }),
            )
            return {
                "sent": True,
                "request_sent": True,
                "http_success": False,
                "certification_status": "Erreur",
                "http_status": status_code,
                "invoice": invoice_name,
                "fne_response": body,
            }

        # 3xx et 5xx : résultat potentiellement ambigu, pas de nouvel envoi.
        _store_fne_result(invoice_name, "En attente", body)
        frappe.log_error(
            title=f"FNE réponse ambiguë HTTP {status_code}",
            message=frappe.as_json({
                "invoice": invoice_name,
                "status": status_code,
                "response": body,
            }),
        )
        return {
            "sent": True,
            "request_sent": True,
            "http_success": False,
            "certification_status": "En attente",
            "http_status": status_code,
            "invoice": invoice_name,
            "fne_response": body,
            "errors": ["Réponse ambiguë : vérifier auprès de la DGI avant tout nouvel envoi."],
        }

    except Exception as exc:
        try:
            _store_fne_result(
                invoice_name,
                "En attente",
                {
                    "outcome": "unknown",
                    "reason": type(exc).__name__,
                    "message": str(exc)[:500],
                },
            )
        except Exception as save_exc:
            frappe.log_error(
                title="FNE : impossible d'enregistrer le statut en attente",
                message=f"{invoice_name}: {type(save_exc).__name__}: {str(save_exc)[:500]}",
            )

        frappe.log_error(
            title="Erreur connexion FNE test",
            message=f"{invoice_name}: {type(exc).__name__}: {str(exc)[:500]}",
        )
        return {
            "sent": True,
            "request_sent": True,
            "certification_status": "En attente",
            "invoice": invoice_name,
            "errors": [
                "Résultat de l'appel incertain. Vérification auprès de la DGI "
                "obligatoire avant toute nouvelle tentative."
            ],
        }




@frappe.whitelist(methods=["GET"])
def get_invoice_diagnostic(invoice_name):
    _require_fne_access()
    """Diagnostic en lecture seule des prérequis FNE."""
    if not frappe.has_permission("Sales Invoice", "read"):
        frappe.throw("Permission insuffisante.")

    doc = frappe.get_doc("Sales Invoice", invoice_name)
    doc.check_permission("read")
    customer = frappe.get_doc("Customer", doc.customer)
    contact = (
        frappe.get_doc("Contact", doc.contact_person)
        if getattr(doc, "contact_person", None)
        else None
    )
    c = _config()

    payment_mode = getattr(doc, "fne_payment_method", None)
    if not payment_mode:
        payment_mode = getattr(doc, "mode_of_payment", None)
    if not payment_mode and getattr(doc, "payments", None):
        modes = {
            p.mode_of_payment
            for p in doc.payments
            if p.mode_of_payment
        }
        if len(modes) == 1:
            payment_mode = next(iter(modes))

    discount_payload_percent = float(doc.additional_discount_percentage or 0)
    if doc.discount_amount and not discount_payload_percent:
        if (
            doc.apply_discount_on == "Net Total"
            and doc.total
            and float(doc.total) > 0
            and float(doc.discount_amount) <= float(doc.total)
        ):
            discount_payload_percent = round(
                float(doc.discount_amount) / float(doc.total) * 100, 6
            )

    result = {
        "invoice": doc.name,
        "docstatus": doc.docstatus,
        "customer": doc.customer,
        "customer_ncc_present": bool(customer.tax_id),
        "customer_phone_present": bool(
            getattr(doc, "contact_phone", None)
            or getattr(doc, "contact_mobile", None)
            or (getattr(contact, "mobile_no", None) if contact else None)
            or (getattr(contact, "phone", None) if contact else None)
            or getattr(customer, "mobile_no", None)
            or getattr(customer, "phone", None)
        ),
        "customer_email_present": bool(
            getattr(doc, "contact_email", None)
            or getattr(customer, "email_id", None)
        ),
        "payment_mode": payment_mode,
        "payment_method": PAYMENT_MAP.get(payment_mode),
        "payment_mode_supported": PAYMENT_MAP.get(payment_mode) is not None,
        "fne_ncc_configured": bool(c["ncc"]),
        "establishment_configured": bool(c["establishment"]),
        "point_of_sale_configured": bool(c["pos"]),
        "discount_amount": doc.discount_amount,
        "discount_percent": doc.additional_discount_percentage,
        "discount_payload_percent": discount_payload_percent,
        "total": doc.total,
        "net_total": doc.net_total,
        "items": [],
    }

    for row in doc.items:
        code = (getattr(row, "fne_tax_code", None) or "").strip().upper()
        codes = [code] if code else []

        result["items"].append({
            "idx": row.idx,
            "item_code": row.item_code,
            "tax_template": getattr(row, "item_tax_template", None),
            "fne_tax_codes": codes,
            "fne_tax_code_configured": code in TAX_CODES,
            "description_present": bool(row.description or row.item_name),
        })

    return result


@frappe.whitelist(methods=["POST"])
def send_fne_synthetic_test():
    _require_fne_access()
    """Envoie une facture fictive à l'API FNE de test uniquement."""
    c = _config()
    parsed = urlparse(c["url"]) if c["url"] else None

    if (
        c["environment"] != "test"
        or not c["enabled"]
        or not parsed
        or parsed.scheme != "http"
        or parsed.netloc != "54.247.95.108"
        or not c["key"]
    ):
        return {
            "sent": False,
            "error": "Refus : endpoint de test non reconnu ou clé absente.",
        }

    payload = {
        "invoiceType": "sale",
        "paymentMethod": "cash",
        "template": "B2C",
        "isRne": False,
        "foreignCurrency": "",
        "foreignCurrencyRate": 0,
        "clientCompanyName": "CLIENT TEST FICTIF",
        "clientPhone": "0101010101",
        "clientEmail": "fne-test@example.com",
        "pointOfSale": c["pos"] or "TEST-POS-001",
        "establishment": c["establishment"] or "DEALTONSITE",
        "items": [
            {
                "reference": "TEST-ARTICLE-001",
                "description": "Article fictif pour test API FNE",
                "quantity": 1,
                "amount": 1000,
                "taxes": ["TVA"],
            }
        ],
    }

    try:
        response = _post_sign(c, payload, "synthetique")
        try:
            body = response.json()
        except ValueError:
            body = {"raw_response": response.text[:2000]}

        safe_headers = {
            k: v for k, v in response.headers.items()
            if k.lower() in (
                "x-request-id", "request-id", "trace-id",
                "x-correlation-id", "content-type"
            )
        }

        if response.status_code >= 400:
            frappe.log_error(
                title=f"FNE HTTP {response.status_code} - test synthétique",
                message=frappe.as_json({
                    "status": response.status_code,
                    "response": body,
                    "response_headers": safe_headers,
                }),
            )

        return {
            "sent": True,
            "request_sent": True,
            "http_success": response.ok,
            "certification_status": "unknown",
            "http_status": response.status_code,
            "response_headers": safe_headers,
            "test_payload": payload,
            "fne_response": body,
        }
    except requests.RequestException as exc:
        return {
            "sent": False,
            "error": type(exc).__name__,
            "message": str(exc)[:500],
        }
def _record_fne_test_result(source, invoice_name, response, body, c):
    valid = False
    reason = "Réponse HTTP non positive."
    reference = None
    token = None
    fne_id = None

    if response.status_code in (200, 201):
        valid, reason, reference, token = _validate_fne_success(body, c)
        if isinstance(body, dict) and isinstance(body.get("invoice"), dict):
            fne_id = body["invoice"].get("id")

    result = {
        "source": source,
        "invoice": invoice_name,
        "http_status": response.status_code,
        "test_status": "Réponse FNE vérifiée" if valid else "À vérifier",
        "validation_reason": reason,
        "fne_reference": reference,
        "fne_token": token,
        "fne_invoice_id": fne_id,
    }

    try:
        frappe.log_error(
            title=f"FNE TEST {source} - {reference or response.status_code}",
            message=frappe.as_json(result),
        )
    except Exception:
        frappe.logger("dealerp.fne").exception(
            "Impossible d'enregistrer la trace du test FNE."
        )

    return result


@frappe.whitelist(methods=["POST"])
def send_test_invoice_override(invoice_name):
    _require_fne_access()
    """Test FNE avec substitutions; facture ERPNext inchangée."""
    if not frappe.has_permission("Sales Invoice", "read"):
        frappe.throw("Permission insuffisante.")

    c = _config()
    parsed = urlparse(c["url"]) if c["url"] else None
    if (
        c["environment"] != "test"
        or not c["enabled"]
        or not c["key"]
        or not parsed
        or parsed.scheme != "http"
        or parsed.netloc != "54.247.95.108"
    ):
        return {"sent": False, "errors": ["Endpoint test non confirmé."]}

    doc = frappe.get_doc("Sales Invoice", invoice_name)
    doc.check_permission("read")
    customer = frappe.get_doc("Customer", doc.customer)
    client_ncc = getattr(customer, "tax_id", None)

    items = []
    for row in doc.items:
        items.append({
            "reference": row.item_code or f"TEST-{row.idx}",
            "description": row.description or row.item_name or "Article test",
            "quantity": row.qty,
            "amount": row.rate,
            "taxes": ["TVAD"],
        })

    payload = {
        "invoiceType": "sale",
        "paymentMethod": "check",
        "template": "B2B" if client_ncc else "B2C",
        "isRne": False,
        "clientCompanyName": customer.customer_name,
        "clientPhone": "0101010101",
        "clientEmail": "info@dealtonsite.ci",
        "pointOfSale": c["pos"],
        "establishment": c["establishment"],
        "items": items,
    }
    if client_ncc:
        payload["clientNcc"] = client_ncc

    # Remise globale convertie en pourcentage pour le test.
    if doc.discount_amount and doc.total:
        payload["discount"] = round(float(doc.discount_amount) / float(doc.total) * 100, 6)

    response = _post_sign(c, payload, "override")
    try:
        body = response.json()
    except ValueError:
        body = {"raw_response": response.text[:2000]}

    if response.status_code >= 400:
        frappe.log_error(
            title=f"FNE HTTP {response.status_code} - test override",
            message=frappe.as_json({
                "invoice": invoice_name,
                "status": response.status_code,
                "response": body,
            }),
        )

    test_result = _record_fne_test_result(
        "B2B override", invoice_name, response, body, c
    )
    return {
        "sent": True,
        "request_sent": True,
        "http_success": response.ok,
        "certification_status": "non applicable - test",
        "test_status": test_result["test_status"],
        "validation_reason": test_result["validation_reason"],
        "http_status": response.status_code,
        "invoice": invoice_name,
        "fne_reference": test_result["fne_reference"],
        "fne_response": body,
    }

@frappe.whitelist(methods=["POST"])
def send_direct_fne_test():
    _require_fne_access()
    """Test autonome FNE : aucune lecture ou modification de facture ERPNext."""
    c = _config()
    parsed = urlparse(c["url"]) if c["url"] else None

    if (
        c["environment"] != "test"
        or not c["enabled"]
        or not c["key"]
        or not parsed
        or parsed.scheme != "http"
        or parsed.netloc != "54.247.95.108"
    ):
        return {
            "request_sent": False,
            "errors": ["Environnement de test non confirmé. Aucun appel effectué."]
        }

    payload = {
        "invoiceType": "sale",
        "paymentMethod": "cash",
        "template": "B2C",
        "isRne": False,
        "foreignCurrency": "",
        "foreignCurrencyRate": 0,
        "clientCompanyName": "CLIENT TEST FICTIF",
        "clientPhone": "0101010101",
        "clientEmail": "fne-test@example.com",
        "pointOfSale": c["pos"],
        "establishment": c["establishment"],
        "items": [
            {
                "reference": "TEST-ARTICLE-001",
                "description": "Article fictif pour test API FNE",
                "quantity": 1,
                "amount": 1000,
                "taxes": ["TVA"],
            }
        ],
    }

    try:
        response = _post_sign(c, payload, "direct")
        try:
            body = response.json()
        except ValueError:
            body = {"raw_response": response.text[:2000]}

        if response.status_code >= 400:
            frappe.log_error(
                title=f"FNE direct test HTTP {response.status_code}",
                message=frappe.as_json({
                    "status": response.status_code,
                    "response": body
                })
            )

        test_result = _record_fne_test_result(
            "B2C direct", None, response, body, c
        )
        return {
            "request_sent": True,
            "http_success": response.ok,
            "certification_status": "non applicable - test",
            "test_status": test_result["test_status"],
            "validation_reason": test_result["validation_reason"],
            "http_status": response.status_code,
            "fne_reference": test_result["fne_reference"],
            "fne_response": body,
            "erpnext_invoice_modified": False
        }

    except requests.RequestException as exc:
        return {
            "request_sent": False,
            "errors": [str(exc)],
            "erpnext_invoice_modified": False
        }
