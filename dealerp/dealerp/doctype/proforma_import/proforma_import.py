import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, flt


class ProformaImport(Document):
    def validate(self):
        if self.customer_accepted and not self.acceptance_date:
            frappe.throw(_("Veuillez renseigner la date d’acceptation."))

        if self.acceptance_date and self.proforma_date:
            if getdate(self.acceptance_date) < getdate(self.proforma_date):
                frappe.msgprint(
                    _("Attention : la date d’acceptation est antérieure à la date de la proforma."),
                    alert=True,
                    indicator="orange",
                )

        if flt(self.discount_amount) < 0:
            frappe.throw(_("La remise ne peut pas être négative."))

    @frappe.whitelist()
    def extract_pdf_text(self):
        if not self.proforma_pdf:
            frappe.throw(_("Veuillez joindre le PDF de la proforma."))

        try:
            from pypdf import PdfReader
        except Exception:
            frappe.throw(_("La bibliothèque pypdf n’est pas disponible dans Frappe."))

        file_name = frappe.db.get_value(
            "File", {"file_url": self.proforma_pdf}, "name"
        )
        if not file_name:
            frappe.throw(_("Le fichier PDF joint est introuvable."))

        file_doc = frappe.get_doc("File", file_name)
        path = file_doc.get_full_path()

        try:
            reader = PdfReader(path)
            extracted = "\n\n".join(
                page.extract_text() or "" for page in reader.pages
            ).strip()
        except Exception:
            frappe.log_error(
                frappe.get_traceback(), "Proforma PDF extraction failed"
            )
            frappe.throw(_("Impossible de lire ce PDF. Vérifiez qu’il est lisible."))

        self.extracted_text = extracted

        # Détection prudente de la TVA dans le texte du PDF.
        self.detected_vat_rate = 0
        self.detected_vat_amount = 0
        self.vat_detection_status = "TVA non détectée"

        amount_match = re.search(
            r"(?im)^\s*TVA\s+([0-9][0-9\s\u00a0.,]*)\s*$",
            extracted,
        )
        rate_match = re.search(
            r"(?im)^.*\bTVA\b.*?(\d{1,2}(?:[,.]\d+)?)\s*%.*$",
            extracted,
        )

        def parse_pdf_number(value):
            value = re.sub(r"[\s\u00a0]", "", value)
            value = value.replace(",", ".")
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        detected_amount = (
            parse_pdf_number(amount_match.group(1)) if amount_match else None
        )
        detected_rate = (
            parse_pdf_number(rate_match.group(1)) if rate_match else None
        )

        if detected_amount is not None:
            self.detected_vat_amount = detected_amount
        if detected_rate is not None:
            self.detected_vat_rate = detected_rate

        if detected_amount == 0 and (detected_rate is None or detected_rate == 0):
            self.vat_detection_status = "TVA à 0 % détectée"
        elif detected_amount is not None and detected_amount > 0:
            self.vat_detection_status = (
                "TVA positive détectée" if detected_rate is not None
                else "Montant TVA détecté sans taux"
            )
        elif detected_rate is not None:
            self.vat_detection_status = "Taux TVA détecté sans montant"

        # Priorité à la référence explicitement libellée "Facture proforma".
        match = re.search(
            r"facture\s+proforma\s+n\s*[°ºo]?\s*[:#\-]?\s*"
            r"(P(?=[A-Z0-9/-]*\d)[A-Z0-9][A-Z0-9/-]{5,})",
            extracted,
            re.I,
        )
        if not match:
            match = re.search(
                r"\bproforma\s+(?:n\s*[°ºo]\s*)?[:#\-]?\s*"
                r"(P(?=[A-Z0-9/-]*\d)[A-Z0-9][A-Z0-9/-]{5,})",
                extracted,
                re.I,
            )
        if match:
            self.proforma_reference = match.group(1).strip()

        # Extraire le nom dans le bloc client, et non celui du vendeur.
        client_match = re.search(
            r"client\s+nom\s*[:\-]\s*(.+?)"
            r"(?=\s+(?:adresse|ncc)\s*[:#\-]|\s*$)",
            extracted,
            re.I | re.S,
        )
        if client_match:
            self.customer_name_from_pdf = re.sub(
                r"\s+", " ", client_match.group(1)
            ).strip(" :-")[:140]

        # Le premier NCC du PDF est souvent celui du vendeur.
        # Chercher le NCC après le marqueur du client.
        self.customer_ncc = ""
        client_marker = re.search(r"client\s+nom\b", extracted, re.I)
        if client_marker:
            client_section = extracted[client_marker.end():]
            ncc_match = re.search(
                r"\bNCC\s*[:#\-]?\s*([A-Z0-9][A-Z0-9\-]{2,})",
                client_section,
                re.I,
            )
            if ncc_match:
                self.customer_ncc = ncc_match.group(1).strip().upper()

        # Détecter la date de la proforma.
        date_match = re.search(
            r"(?:date\s*(?:de\s*la\s*proforma)?|date\s*et\s*heure)"
            r"\s*[:\-]?\s*(\d{2}/\d{2}/\d{4})",
            extracted,
            re.I,
        )
        if date_match:
            from datetime import datetime
            try:
                self.proforma_date = datetime.strptime(
                    date_match.group(1), "%d/%m/%Y"
                ).date()
            except ValueError:
                pass

        # Détecter la remise globale.
        discount_match = re.search(
            r"\bREMISE\s+([\d\s\u00a0.,]+?)(?=\s+TOTAL\s+HT\s+APRÈS|\s+TOTAL\s+HT|\s*$)",
            extracted,
            re.I,
        )
        parsed_discount = None
        if discount_match:
            raw_discount = discount_match.group(1).strip()
            raw_discount = re.sub(r"[\s\u00a0]", "", raw_discount)
            raw_discount = raw_discount.replace(",", ".")
            try:
                parsed_discount = float(raw_discount)
                self.discount_amount = parsed_discount
            except ValueError:
                parsed_discount = None

        # Lire les lignes dans la zone du tableau, indépendamment du catalogue.
        table_match = re.search(
            r"Désignation\s+P\.?\s*U\.?\s+HT.*?Montant\s+HT(.*?)(?=\bTOTAL\s+HT\b)",
            extracted,
            re.I | re.S,
        )
        table_text = table_match.group(1) if table_match else ""
        parsed_rows = []
        missing_rows = []

        # Les codes doivent être extraits du tableau, pas des mentions légales.
        code_matches = list(re.finditer(r"\b[A-Z]{2,}[A-Z0-9]*-\d{2,}\b", table_text, re.I))

        item_group = None
        if not item_group or not frappe.db.exists("Item Group", item_group):
            groups = frappe.get_all(
                "Item Group", filters={"is_group": 0}, fields=["name"], limit_page_length=1
            )
            item_group = groups[0]["name"] if groups else None

        stock_uom = "Nos" if frappe.db.exists("UOM", "Nos") else None
        if not stock_uom:
            uoms = frappe.get_all("UOM", fields=["name"], limit_page_length=1)
            stock_uom = uoms[0]["name"] if uoms else None

        for idx, code_match in enumerate(code_matches):
            code = code_match.group(0).strip()
            segment_start = code_match.end()
            segment_end = (
                code_matches[idx + 1].start()
                if idx + 1 < len(code_matches)
                else len(table_text)
            )
            segment = table_text[segment_start:segment_end]

            price_qty = re.search(
                r"(?P<rate>\d{1,3}(?:[\s\u00a0]\d{3})+|\d+)"
                r"\s+(?P<qty>\d+(?:[.,]\d+)?)\s+Unité\b",
                segment,
                re.I,
            )
            if not price_qty:
                missing_rows.append(code)
                continue

            description = re.sub(r"\s+", " ", segment[:price_qty.start()]).strip(" :-")
            description = re.sub(r"^(?:Désignation\s+)?", "", description, flags=re.I).strip()
            if not description:
                description = code

            raw_rate = re.sub(r"[\s\u00a0]", "", price_qty.group("rate"))
            try:
                rate = float(raw_rate.replace(",", "."))
                qty = float(price_qty.group("qty").replace(",", "."))
            except ValueError:
                missing_rows.append(code)
                continue

            # 1) Priorité au code exact imprimé sur la proforma.
            item_code = code if frappe.db.exists("Item", code) else None

            # 2) Sinon, réutiliser une désignation identique existante.
            if not item_code:
                same_name = frappe.get_all(
                    "Item",
                    filters={"item_name": description, "disabled": 0},
                    fields=["name"],
                    limit_page_length=2,
                )
                if len(same_name) == 1:
                    item_code = same_name[0]["name"]

            # 3) Sinon, créer l'article à partir de la proforma.
            if not item_code:
                if not item_group or not stock_uom:
                    frappe.throw(
                        _("Impossible de créer l'article {0} : configurez un groupe d'articles et une unité de mesure dans ERPNext.").format(code)
                    )
                item = frappe.get_doc({
                    "doctype": "Item",
                    "item_code": code,
                    "item_name": description[:140],
                    "description": description,
                    "item_group": item_group,
                    "stock_uom": stock_uom,
                    "is_stock_item": 0,
                    "is_sales_item": 1,
                    "is_purchase_item": 0,
                })
                item.insert(ignore_permissions=True)
                item_code = item.name

            parsed_rows.append({
                "item_code": item_code,
                "description": description,
                "qty": qty,
                "rate": rate,
                "amount": qty * rate,
            })

        # Ne remplacer les lignes que si le PDF a livré des lignes analysables.
        if parsed_rows:
            self.set("items", [])
            for row in parsed_rows:
                self.append("items", row)

        self._find_customer_by_ncc()

        return {
            "extracted_text": self.extracted_text,
            "proforma_reference": self.proforma_reference,
            "customer_ncc": self.customer_ncc,
            "customer_name_from_pdf": self.customer_name_from_pdf,
            "customer": self.customer,
            "proforma_date": str(self.proforma_date) if self.proforma_date else None,
            "discount_amount": self.discount_amount,
            "vat_detection_status": self.vat_detection_status,
            "detected_vat_rate": self.detected_vat_rate,
            "detected_vat_amount": self.detected_vat_amount,
            "items": parsed_rows,
            "missing_item_rows": missing_rows,
        }

    def _find_customer_by_ncc(self):
        if not self.customer_ncc:
            return

        matches = frappe.get_all(
            "Customer",
            filters={"tax_id": self.customer_ncc.strip()},
            fields=["name", "customer_name", "tax_id"],
            limit_page_length=3,
        )

        if len(matches) == 1:
            self.customer = matches[0]["name"]
        elif len(matches) > 1:
            frappe.msgprint(
                _("Plusieurs clients correspondent à ce NCC. Choisissez le bon client."),
                alert=True,
                indicator="orange",
            )
        else:
            frappe.msgprint(
                _("Aucun client trouvé avec ce NCC. Sélectionnez un client existant."),
                alert=True,
                indicator="orange",
            )

    @frappe.whitelist()
    def find_customer(self):
        self._find_customer_by_ncc()
        return {"customer": self.customer}

    @frappe.whitelist()
    def create_sales_order_draft(self):
        self.reload()

        if self.sales_order:
            if frappe.db.exists("Sales Order", self.sales_order):
                frappe.throw(
                    _("Une commande existe déjà pour cet import : {0}.").format(
                        self.sales_order
                    )
                )
            self.sales_order = None

        if not self.customer_accepted:
            frappe.throw(_("Confirmez l’acceptation de la proforma avant de continuer."))
        if not self.acceptance_date:
            frappe.throw(_("Veuillez renseigner la date d’acceptation."))
        if not self.customer or not frappe.db.exists("Customer", self.customer):
            frappe.throw(_("Sélectionnez un client ERPNext existant."))
        if not self.company or not frappe.db.exists("Company", self.company):
            frappe.throw(_("Sélectionnez une société ERPNext valide."))
        if not self.proforma_reference:
            frappe.throw(_("La référence de la proforma est obligatoire."))
        if not self.items:
            frappe.throw(_("Ajoutez au moins une ligne d’article."))
        if not self.proforma_pdf:
            frappe.throw(_("Le PDF source est obligatoire."))

        duplicate = frappe.db.exists(
            "Sales Order",
            {
                "customer": self.customer,
                "company": self.company,
                "docstatus": ["!=", 2],
                "customer_reference": self.proforma_reference,
            },
        )
        if duplicate:
            frappe.throw(
                _("Une commande portant déjà cette référence existe : {0}.").format(
                    duplicate
                )
            )

        order = frappe.new_doc("Sales Order")
        order.customer = self.customer
        order.company = self.company
        order.transaction_date = self.acceptance_date
        order.delivery_date = self.acceptance_date
        order.customer_reference = self.proforma_reference
        vat_mode = self.vat_mode or "Automatique"
        apply_vat = False

        if vat_mode == "Oui":
            apply_vat = True
        elif vat_mode == "Non":
            apply_vat = False
        elif vat_mode == "Automatique":
            if self.vat_detection_status == "TVA à 0 % détectée":
                apply_vat = False
            elif (
                self.vat_detection_status == "TVA positive détectée"
                and flt(self.detected_vat_rate) > 0
            ):
                apply_vat = True
            else:
                frappe.throw(
                    _("La TVA n’a pas pu être déterminée avec certitude. "
                      "Vérifiez le PDF puis choisissez Oui ou Non dans Mode TVA.")
                )
        else:
            frappe.throw(_("Choisissez un mode TVA valide."))

        if apply_vat:
            tax_template_name = "Ivory Coast - DEAL"
            tax_template = frappe.db.get_value(
                "Sales Taxes and Charges Template",
                tax_template_name,
                ["company", "disabled"],
                as_dict=True,
            )
            if (
                not tax_template
                or tax_template.company != self.company
                or tax_template.disabled
            ):
                frappe.throw(
                    _("Le modèle de taxes Ivory Coast - DEAL est absent, désactivé "
                      "ou ne correspond pas à la société sélectionnée.")
                )
            order.taxes_and_charges = tax_template_name

        for row in self.items:
            if not row.item_code:
                frappe.throw(_("Chaque ligne doit contenir un code article."))
            if not frappe.db.exists("Item", row.item_code):
                frappe.throw(_("L’article {0} n’existe pas dans ERPNext.").format(
                    row.item_code
                ))
            if flt(row.qty) <= 0:
                frappe.throw(_("La quantité doit être positive pour {0}.").format(
                    row.item_code
                ))

            order.append("items", {
                "item_code": row.item_code,
                "description": row.description or row.item_code,
                "qty": row.qty,
                "rate": row.rate,
            })

        if flt(self.discount_amount) > 0:
            order.discount_amount = flt(self.discount_amount)
            order.apply_discount_on = "Net Total"

        order.remarks = _(
            "Créée depuis l’import de proforma {0}. Acceptation client du {1}."
        ).format(self.proforma_reference, self.acceptance_date)

        order.insert()

        self.sales_order = order.name
        self.processing_status = "Commande créée"
        self.save()

        return {
            "sales_order": order.name,
            "message": _(
                "Commande créée en brouillon. Vérifiez-la puis soumettez-la "
                "pour déclencher le mécanisme Dealerp existant."
            ),
        }
