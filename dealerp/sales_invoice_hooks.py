import frappe

from dealerp.validation import (
    validate_same_company,
    validate_invoice_reference,
    validate_invoice_analytic_link,
    validate_invoice_prestation_lines,
)
from dealerp.services.billing_rule_service import calculate_rule

from dealerp.financial import (
    recalculate_expedition,
    recalculate_prestation,
)


def validate_invoice_dossier(doc):
    """
    Le Dossier est obligatoire pour toute facture client Dealerp.

    Le Dossier est le parent métier de l'activité.
    Toute Expédition ou Prestation éventuellement liée à la facture
    doit appartenir au même Dossier.
    """

    # --------------------------------------------------
    # DOSSIER OBLIGATOIRE
    # --------------------------------------------------

    if not doc.custom_dossier:
        frappe.throw(
            "Cette facture doit obligatoirement être rattachée à un Dossier."
        )

    dossier = frappe.db.get_value(
        "Dossier",
        doc.custom_dossier,
        [
            "name",
            "customer",
            "company",
        ],
        as_dict=True,
    )

    if not dossier:
        frappe.throw(
            f"Le Dossier {doc.custom_dossier} n'existe pas."
        )

    # --------------------------------------------------
    # COHERENCE CLIENT
    # --------------------------------------------------

    if (
        doc.customer
        and dossier.customer
        and doc.customer != dossier.customer
    ):
        frappe.throw(
            f"Le client de la facture ({doc.customer}) "
            f"ne correspond pas au client du Dossier "
            f"({dossier.customer})."
        )

    # --------------------------------------------------
    # COHERENCE EXPEDITION
    # --------------------------------------------------

    if doc.custom_expedition_shipment:

        expedition_dossier = frappe.db.get_value(
            "Expedition",
            doc.custom_expedition_shipment,
            "deal_dossier",
        )

        if not expedition_dossier:
            frappe.throw(
                "L'expédition sélectionnée n'est rattachée à aucun Dossier."
            )

        if expedition_dossier != doc.custom_dossier:
            frappe.throw(
                "L'expédition sélectionnée appartient à un autre Dossier."
            )

    # --------------------------------------------------
    # COHERENCE PRESTATION
    # --------------------------------------------------

    if doc.custom_prestation:

        prestation_dossier = frappe.db.get_value(
            "Prestation",
            doc.custom_prestation,
            "dossier",
        )

        if not prestation_dossier:
            frappe.throw(
                "La prestation sélectionnée n'est rattachée à aucun Dossier."
            )

        if prestation_dossier != doc.custom_dossier:
            frappe.throw(
                "La prestation sélectionnée appartient à un autre Dossier."
            )


def _recalculate(doc):
    """
    Recalcule les éléments financiers liés à la facture.

    Une facture Dealerp peut être rattachée à une Expédition,
    une Prestation et obligatoirement à un Dossier.
    """

    if doc.custom_prestation:
        recalculate_prestation(
            doc.custom_prestation
        )

    if doc.custom_dossier:
        from dealerp.financial import recalculate_dossier

        recalculate_dossier(
            doc.custom_dossier
        )


def ensure_automatic_honoraires(doc):
    """Ajoute automatiquement les honoraires ciblés par article."""

    # Les honoraires automatiques ne doivent être ajoutés
    # que sur une facture brouillon.
    if doc.docstatus != 0:
        return

    if not doc.custom_prestation:
        return

    original_items = list(doc.items or [])

    existing_rules = {
        row.get('custom_deal_billing_rule')
        for row in original_items
        if row.get('custom_deal_billing_rule')
    }

    rules = frappe.get_all(
        'Deal Billing Rule',
        filters={
            'is_active': 1,
            'base_type': 'Prestation',
            'base_item': doc.custom_prestation,
        },
        fields=[
            'name',
            'target_item',
            'calculation_type',
            'base_type',
            'base_item',
            'percentage',
            'fixed_amount',
            'minimum_amount',
            'maximum_amount',
            'article_concerne',
        ],
    )

    targeted_rules = {}

    for rule_data in rules:
        rule = frappe._dict(rule_data)

        if rule.get('article_concerne'):
            targeted_rules.setdefault(
                rule.article_concerne,
                []
            ).append(rule)

    for row in original_items:
        item_code = row.get('item_code')

        if not item_code:
            continue

        for rule in targeted_rules.get(item_code, []):
            if rule.name in existing_rules:
                continue

            calculation = calculate_rule(rule)

            if (
                not calculation.get('ok')
                or calculation.get('montant', 0) <= 0
            ):
                continue

            if (
                not rule.get('target_item')
                or not frappe.db.exists('Item', rule.target_item)
            ):
                frappe.throw(
                    f"L'article d'honoraire de la règle {rule.name} n'existe pas."
                )

            doc.append('items', {
                'item_code': rule.target_item,
                'qty': 1,
                'rate': calculation['montant'],
                'custom_deal_billing_rule': rule.name,
            })

            existing_rules.add(rule.name)


def ensure_honoraires_prestation_lines(doc):
    """Crée les lignes de prestation d'honoraires au moment de l'enregistrement."""
    if not doc.custom_prestation:
        return

    for row in doc.items or []:
        if row.get("custom_prestation_ligne") or not row.get("custom_deal_billing_rule"):
            continue

        rule = row.get("custom_deal_billing_rule")
        if not frappe.db.exists("Deal Billing Rule", rule):
            frappe.throw(f"La règle d'honoraires {rule} n'existe pas.")

        dossier = frappe.db.get_value("Prestation", doc.custom_prestation, "dossier")
        if not dossier:
            frappe.throw(f"La Prestation {doc.custom_prestation} n'est pas rattachée à un Dossier.")

        expedition = doc.custom_expedition_shipment
        if expedition:
            expedition_dossier = frappe.db.get_value("Expedition", expedition, "deal_dossier")
            if not expedition_dossier:
                frappe.throw("L'expédition sélectionnée n'est rattachée à aucun Dossier.")
            if expedition_dossier != dossier:
                frappe.throw("L'Expédition et la Prestation doivent appartenir au même Dossier.")

        ligne = frappe.get_doc({
            "doctype": "Prestation Ligne",
            "prestation": doc.custom_prestation,
            "item": row.item_code,
            "nature": "Honoraire",
            "refacturable": 1,
            "expedition": expedition,
            "qty": row.qty or 1,
            "vente_unitaire_prevue": row.rate or 0,
            "observation": f"Honoraires générés par la règle {rule}.",
        })
        ligne.insert()
        row.custom_prestation_ligne = ligne.name

def on_validate(doc, method):
    _block_certified_invoice_change(doc, method)

    # Le Dossier est désormais le rattachement métier obligatoire.
    validate_invoice_dossier(doc)
    validate_invoice_analytic_link(doc)

    # Conservation de la validation existante.
    validate_invoice_reference(doc)
    ensure_automatic_honoraires(doc)
    ensure_honoraires_prestation_lines(doc)
    validate_invoice_prestation_lines(doc)


def on_submit(doc, method):

    validate_invoice_dossier(doc)

    validate_same_company(
        doc,
        doc.custom_expedition_shipment
    )

    _recalculate(doc)


def on_cancel(doc, method):
    _recalculate(doc)


def on_update_after_submit(doc, method):
    _recalculate(doc)


def on_trash(doc, method):
    _block_certified_invoice_change(doc, method)

    if (
        doc.custom_prestation
        and frappe.db.exists("Prestation", doc.custom_prestation)
    ):
        recalculate_prestation(doc.custom_prestation)

    if doc.custom_dossier:
        from dealerp.financial import recalculate_dossier
        recalculate_dossier(doc.custom_dossier)


def _is_fne_certified(doc):
    """Indique si la facture porte un statut de certification FNE confirmé."""
    return (doc.get("custom_fne_status") or "").strip() == "Certifiée"


def _block_certified_invoice_change(doc, method=None):
    """Verrouille les factures certifiées et protège leur statut FNE."""
    trusted_fne_update = bool(
        getattr(frappe.flags, "fne_certification_update", False)
    )

    saved_status = None
    if doc.name and not doc.is_new():
        saved_status = frappe.db.get_value(
            "Sales Invoice",
            doc.name,
            "custom_fne_status",
        )

    incoming_status = (doc.get("custom_fne_status") or "").strip()

    if (
        incoming_status == "Certifiée"
        and saved_status != "Certifiée"
        and not trusted_fne_update
    ):
        frappe.throw(
            "Le statut « Certifiée » ne peut être attribué que par le "
            "connecteur FNE après confirmation de la certification."
        )

    if saved_status == "Certifiée":
        frappe.throw(
            "Cette facture est certifiée par la FNE et est verrouillée. "
            "Toute correction doit suivre la procédure de régularisation appropriée."
        )


def before_cancel_fne_lock(doc, method=None):
    """Empêche l'annulation ERPNext d'une facture certifiée."""
    if frappe.db.get_value(
        "Sales Invoice",
        doc.name,
        "custom_fne_status",
    ) == "Certifiée":
        frappe.throw(
            "Cette facture est certifiée par la FNE : l'annulation ERPNext est interdite."
        )
