import frappe

def validate_journal_entry_dossiers(doc, method=None):
    for row in doc.get("accounts") or []:
        dossier = row.get("custom_dossier")
        prestation = row.get("custom_prestation")
        expedition = row.get("custom_expedition_shipment")

        if not any((dossier, prestation, expedition)):
            continue

        account = row.get("account")
        if not account or frappe.db.get_value(
            "Account", account, "root_type"
        ) != "Expense":
            frappe.throw(
                f"Ligne {row.idx} : rattachements Dealerp réservés aux comptes de charges."
            )

        if not dossier:
            frappe.throw(
                f"Ligne {row.idx} : Dossier obligatoire avec Prestation ou Expédition."
            )

        dossier_data = frappe.db.get_value(
            "Dossier", dossier,
            ["name", "company", "customer"],
            as_dict=True,
        )

        if not dossier_data:
            frappe.throw(f"Ligne {row.idx} : Dossier {dossier} introuvable.")

        if dossier_data.company and dossier_data.company != doc.company:
            frappe.throw(f"Ligne {row.idx} : société du Dossier différente.")

        if row.get("party_type") == "Customer":
            customer = row.get("party")
            if not customer:
                frappe.throw(
                    f"Ligne {row.idx} : sélectionnez le Client avant le Dossier."
                )
            if dossier_data.customer != customer:
                frappe.throw(
                    f"Ligne {row.idx} : le Dossier {dossier} n'appartient pas au Client {customer}."
                )

        if prestation and frappe.db.get_value(
            "Prestation", prestation, "dossier"
        ) != dossier:
            frappe.throw(
                f"Ligne {row.idx} : Prestation rattachée à un autre Dossier."
            )

        if expedition and frappe.db.get_value(
            "Expedition", expedition, "deal_dossier"
        ) != dossier:
            frappe.throw(
                f"Ligne {row.idx} : Expédition rattachée à un autre Dossier."
            )

def _recalculate_linked_dossiers(doc):
    from dealerp.financial import recalculate_dossier
    names = {r.get("custom_dossier") for r in (doc.get("accounts") or []) if r.get("custom_dossier")}
    for name in names:
        recalculate_dossier(name)

def on_submit(doc, method=None):
    _recalculate_linked_dossiers(doc)

def on_cancel(doc, method=None):
    _recalculate_linked_dossiers(doc)

def on_update_after_submit(doc, method=None):
    _recalculate_linked_dossiers(doc)

def on_trash(doc, method=None):
    _recalculate_linked_dossiers(doc)
