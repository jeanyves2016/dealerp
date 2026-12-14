import frappe
from frappe.utils import add_days

from dealerp.api.dealerp_v1_habilitations import has_permission


def create_prestation_tasks(prestation_name):
    prestation = frappe.get_doc("Prestation", prestation_name)

    # Ne pas recréer les tâches si elles existent déjà
    if frappe.db.exists("Task", {"custom_prestation": prestation.name}):
        return

    # Une prestation doit avoir un type pour générer ses tâches
    if not prestation.prestation_type:
        return

    modele = frappe.get_doc(
        "Prestation Type",
        prestation.prestation_type
    )

    start_date = prestation.date_debut or frappe.utils.today()
    previous_task = None

    for row in modele.tasks:
        task = frappe.get_doc({
            "doctype": "Task",
            "subject": row.task_name,
            "description": row.description,
            "priority": row.priority or "Medium",
            "status": "Open",
            "exp_start_date": start_date,
            "exp_end_date": add_days(
                start_date,
                row.expected_days or 0
            ),
            "custom_prestation": prestation.name,
            "custom_dossier": prestation.dossier,
        })

        task.insert(ignore_permissions=True)

        # La tâche courante dépend de la tâche précédente
        if previous_task:
            task.append(
                "depends_on",
                {
                    "task": previous_task.name
                }
            )
            task.save(ignore_permissions=True)

        previous_task = task

    frappe.db.commit()


def recalculate_prestation(prestation_name: str):
    """Recalcule les KPI financiers HT d'une prestation à partir des lignes de facture."""

    prestation = frappe.get_doc("Prestation", prestation_name)

    lignes = frappe.get_all(
        "Prestation Ligne",
        filters={"prestation": prestation_name},
        fields=["name"],
    )

    purchase_total = 0
    sales_total = 0

    for ligne in lignes:
        purchase_amount = frappe.db.sql("""
            SELECT COALESCE(SUM(pii.net_amount), 0)
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi
                ON pi.name = pii.parent
            WHERE pi.docstatus = 1
              AND pii.custom_prestation_ligne = %s
        """, ligne.name)[0][0]

        sales_amount = frappe.db.sql("""
            SELECT COALESCE(SUM(sii.net_amount), 0)
            FROM `tabSales Invoice Item` sii
            INNER JOIN `tabSales Invoice` si
                ON si.name = sii.parent
            WHERE si.docstatus = 1
              AND sii.custom_prestation_ligne = %s
        """, ligne.name)[0][0]

        purchase_amount = frappe.utils.flt(purchase_amount)
        sales_amount = frappe.utils.flt(sales_amount)

        frappe.db.set_value(
            "Prestation Ligne",
            ligne.name,
            {
                "cout_reel": purchase_amount,
                "vente_reelle": sales_amount,
            },
            update_modified=False,
        )

        purchase_total += purchase_amount
        sales_total += sales_amount

    purchase_total = frappe.utils.flt(purchase_total)
    sales_total = frappe.utils.flt(sales_total)

    margin = sales_total - purchase_total

    if sales_total:
        profitability = round(
            margin * 100 / sales_total,
            2,
        )
    else:
        profitability = 0

    prestation.db_set("total_cost", purchase_total)
    prestation.db_set("invoiced_revenue", sales_total)
    prestation.db_set("actual_margin", margin)
    prestation.db_set("profitability_percent", profitability)

    return {
        "purchase_total": purchase_total,
        "sales_total": sales_total,
        "margin": margin,
        "profitability": profitability,
    }


@frappe.whitelist()
def get_financial_details(prestation_name):
    """
    Retourne le détail financier d'une Prestation.

    Parcours :
        Prestation
            -> Factures clients / fournisseurs
            -> Règlements via Payment Entry Reference
    """

    # --------------------------------------------------
    # SECURITE REPORTING FINANCIER
    # --------------------------------------------------

    if not has_permission("REPORTING_FINANCIER"):
        return {
            "sales_invoices": [],
            "purchase_invoices": [],
            "payments": [],
            "collected_revenue": 0,
            "outstanding_revenue": 0,
            "collection_percent": 0,
        }

    # --------------------------------------------------
    # FACTURES CLIENTS
    # --------------------------------------------------

    sales_invoices = frappe.get_all(
        "Sales Invoice",
        filters={
            "custom_prestation": prestation_name,
            "docstatus": ["!=", 2],
        },
        fields=[
            "name",
            "posting_date",
            "due_date",
            "customer",
            "grand_total",
            "outstanding_amount",
            "status",
            "docstatus",
        ],
        order_by="posting_date asc, creation asc",
    )

    # --------------------------------------------------
    # FACTURES FOURNISSEURS
    # --------------------------------------------------

    purchase_invoices = frappe.get_all(
        "Purchase Invoice",
        filters={
            "custom_prestation": prestation_name,
            "docstatus": ["!=", 2],
        },
        fields=[
            "name",
            "posting_date",
            "due_date",
            "supplier",
            "grand_total",
            "outstanding_amount",
            "status",
            "docstatus",
        ],
        order_by="posting_date asc, creation asc",
    )

    # --------------------------------------------------
    # REGLEMENTS
    #
    # Le rattachement se fait via :
    #
    # Payment Entry
    #       ↓
    # Payment Entry Reference
    #       ↓
    # Sales / Purchase Invoice
    #       ↓
    # custom_prestation
    # --------------------------------------------------

    payments = frappe.db.sql(
        """
        SELECT
            pe.name,
            pe.posting_date,
            pe.payment_type,
            pe.party_type,
            pe.party,
            pe.paid_amount,
            pe.total_allocated_amount,
            pe.status,
            per.reference_doctype,
            per.reference_name,
            per.allocated_amount
        FROM `tabPayment Entry` pe
        INNER JOIN `tabPayment Entry Reference` per
            ON per.parent = pe.name
        INNER JOIN `tabSales Invoice` si
            ON si.name = per.reference_name
        WHERE
            pe.docstatus = 1
            AND per.reference_doctype = 'Sales Invoice'
            AND si.docstatus = 1
            AND si.custom_prestation = %s

        UNION ALL

        SELECT
            pe.name,
            pe.posting_date,
            pe.payment_type,
            pe.party_type,
            pe.party,
            pe.paid_amount,
            pe.total_allocated_amount,
            pe.status,
            per.reference_doctype,
            per.reference_name,
            per.allocated_amount
        FROM `tabPayment Entry` pe
        INNER JOIN `tabPayment Entry Reference` per
            ON per.parent = pe.name
        INNER JOIN `tabPurchase Invoice` pi
            ON pi.name = per.reference_name
        WHERE
            pe.docstatus = 1
            AND per.reference_doctype = 'Purchase Invoice'
            AND pi.docstatus = 1
            AND pi.custom_prestation = %s

        ORDER BY posting_date ASC, name ASC
        """,
        (prestation_name, prestation_name),
        as_dict=True,
    )

    # --------------------------------------------------
    # KPI ENCAISSEMENT CLIENT
    # --------------------------------------------------

    invoiced_revenue = sum(
        frappe.utils.flt(row.grand_total)
        for row in sales_invoices
        if row.docstatus == 1
    )

    outstanding_revenue = sum(
        frappe.utils.flt(row.outstanding_amount)
        for row in sales_invoices
        if row.docstatus == 1
    )

    # Encaissements réels : allocations des paiements clients soumis.
    collected_result = frappe.db.sql(
        """
        SELECT COALESCE(SUM(per.allocated_amount), 0)
        FROM `tabPayment Entry Reference` per
        INNER JOIN `tabPayment Entry` pe
            ON pe.name = per.parent
        INNER JOIN `tabSales Invoice` si
            ON si.name = per.reference_name
        WHERE pe.docstatus = 1
          AND per.reference_doctype = 'Sales Invoice'
          AND si.docstatus = 1
          AND si.custom_prestation = %s
        """,
        prestation_name,
    )

    collected_revenue = frappe.utils.flt(
        collected_result[0][0] if collected_result else 0
    )

    if invoiced_revenue:
        collection_percent = round(
            collected_revenue * 100 / invoiced_revenue,
            2,
        )
    else:
        collection_percent = 0

    return {
        "sales_invoices": sales_invoices,
        "purchase_invoices": purchase_invoices,
        "payments": payments,
        "collected_revenue": collected_revenue,
        "outstanding_revenue": outstanding_revenue,
        "collection_percent": collection_percent,
    }
