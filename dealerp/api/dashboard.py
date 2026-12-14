import frappe
from frappe.utils import flt


# =========================================================
# HABILITATIONS DEALERP
# =========================================================

def get_current_habilitations():
    """
    Retourne les habilitations DealERP de l'utilisateur courant.
    Les accès sont pilotés par le DocType DealERP Habilitation,
    et non par les Role Profiles.
    """

    user = frappe.session.user

    if not user or user == "Guest":
        return {
            "dashboard_logistique": False,
            "reporting_operationnel": False,
            "reporting_financier": False,
        }

    data = frappe.db.get_value(
        "DealERP Habilitation",
        {"user": user},
        [
            "dashboard_logistique",
            "reporting_operationnel",
            "reporting_financier",
        ],
        as_dict=True,
    )

    return data or {
        "dashboard_logistique": False,
        "reporting_operationnel": False,
        "reporting_financier": False,
    }


def can_view_financial_reporting():
    """
    L'accès au reporting financier est exclusivement piloté
    par l'habilitation Reporting financier de l'utilisateur.
    """

    data = get_current_habilitations()

    return bool(data.get("reporting_financier"))


@frappe.whitelist()
def get_dashboard_data():

    # =========================================================
    # HABILITATIONS COURANTES
    # =========================================================

    habilitations = get_current_habilitations()

    can_view_dashboard = bool(
        habilitations.get("dashboard_logistique")
    )

    can_view_operational = bool(
        habilitations.get("reporting_operationnel")
    )

    can_view_financial = bool(
        habilitations.get("reporting_financier")
    )

    # =========================================================
    # SÉCURITÉ : PAS D'ACCÈS AU DASHBOARD
    # =========================================================

    if not can_view_dashboard:
        return {
            "can_view_dashboard": False,
            "can_view_operational": False,
            "can_view_financial": False,

            "dossiers": 0,
            "expeditions": 0,
            "prestations": 0,
            "taches": 0,
            "taches_en_retard": 0,

            "ca": 0,
            "encaissements": 0,
            "impayes": 0,
            "taux_encaissement": 0,

            "dossiers_recents": [],
            "expeditions_recentes": [],
            "evolution_financiere": [],
        }

    # =========================================================
    # STRUCTURE DE RÉPONSE
    # =========================================================

    data = {
        "can_view_dashboard": True,
        "can_view_operational": can_view_operational,
        "can_view_financial": can_view_financial,

        "dossiers": 0,
        "expeditions": 0,
        "prestations": 0,
        "taches": 0,
        "taches_en_retard": 0,

        "ca": 0,
        "encaissements": 0,
        "impayes": 0,
        "taux_encaissement": 0,

        "dossiers_recents": [],
        "expeditions_recentes": [],
        "evolution_financiere": [],
    }

    # =========================================================
    # REPORTING OPÉRATIONNEL
    # =========================================================

    if can_view_operational:

        data["dossiers"] = frappe.db.count("Dossier")

        data["expeditions"] = frappe.db.count("Expedition")

        data["prestations"] = frappe.db.count("Prestation")

        data["taches"] = frappe.db.count("Task")

        data["taches_en_retard"] = frappe.db.count(
            "Task",
            {"status": "Overdue"},
        )

        # -----------------------------------------------------
        # DOSSIERS RÉCENTS
        # -----------------------------------------------------

        data["dossiers_recents"] = frappe.get_all(
            "Dossier",
            fields=[
                "name",
                "customer",
                "company",
                "owner_user",
                "priority",
                "modified",
            ],
            order_by="modified desc",
            limit_page_length=5,
        )

        # -----------------------------------------------------
        # EXPÉDITIONS RÉCENTES
        # -----------------------------------------------------

        data["expeditions_recentes"] = frappe.get_all(
            "Expedition",
            fields=[
                "name",
                "custom_client",
                "custom_responsable",
                "operation_type",
                "mode_transport",
                "deal_dossier",
                "modified",
            ],
            order_by="modified desc",
            limit_page_length=5,
        )

    # =========================================================
    # REPORTING FINANCIER
    # =========================================================

    if can_view_financial:

        # -----------------------------------------------------
        # CHIFFRE D'AFFAIRES DEALERP
        # -----------------------------------------------------
        # Le financier Dealerp repose uniquement sur les factures
        # rattachées à une Prestation.
        # Une facture ERPNext orpheline reste hors du cockpit Dealerp.

        sales = frappe.db.sql("""
            SELECT COALESCE(SUM(si.base_grand_total), 0)
            FROM `tabSales Invoice` si
            INNER JOIN `tabPrestation` p
                ON p.name = si.custom_prestation
            WHERE si.docstatus = 1
              AND si.custom_prestation IS NOT NULL
              AND si.custom_prestation != ''
        """)

        data["ca"] = (
            flt(sales[0][0])
            if sales
            else 0
        )

        # -----------------------------------------------------
        # ENCAISSEMENTS DEALERP
        # -----------------------------------------------------
        # Seuls les règlements affectés aux factures Dealerp
        # sont comptabilisés.

        payments = frappe.db.sql("""
            SELECT COALESCE(SUM(per.allocated_amount), 0)
            FROM `tabPayment Entry Reference` per
            INNER JOIN `tabPayment Entry` pe
                ON pe.name = per.parent
            INNER JOIN `tabSales Invoice` si
                ON si.name = per.reference_name
            INNER JOIN `tabPrestation` p
                ON p.name = si.custom_prestation
            WHERE pe.docstatus = 1
              AND pe.payment_type = 'Receive'
              AND per.reference_doctype = 'Sales Invoice'
              AND si.docstatus = 1
              AND si.custom_prestation IS NOT NULL
              AND si.custom_prestation != ''
        """)

        data["encaissements"] = (
            flt(payments[0][0])
            if payments
            else 0
        )

        # -----------------------------------------------------
        # IMPAYÉS DEALERP
        # -----------------------------------------------------

        outstanding = frappe.db.sql("""
            SELECT COALESCE(SUM(si.outstanding_amount), 0)
            FROM `tabSales Invoice` si
            INNER JOIN `tabPrestation` p
                ON p.name = si.custom_prestation
            WHERE si.docstatus = 1
              AND si.outstanding_amount > 0
              AND si.custom_prestation IS NOT NULL
              AND si.custom_prestation != ''
        """)

        data["impayes"] = (
            flt(outstanding[0][0])
            if outstanding
            else 0
        )

        # -----------------------------------------------------
        # TAUX D'ENCAISSEMENT
        # -----------------------------------------------------

        if data["ca"]:
            data["taux_encaissement"] = round(
                (
                    data["encaissements"]
                    / data["ca"]
                ) * 100,
                1,
            )

        # -----------------------------------------------------
        # ÉVOLUTION FINANCIÈRE
        # -----------------------------------------------------

        monthly = frappe.db.sql("""
            SELECT
                DATE_FORMAT(si.posting_date, '%Y-%m') AS month,
                COALESCE(SUM(si.base_grand_total), 0) AS ca
            FROM `tabSales Invoice` si
            INNER JOIN `tabPrestation` p
                ON p.name = si.custom_prestation
            WHERE si.docstatus = 1
              AND si.custom_prestation IS NOT NULL
              AND si.custom_prestation != ''
              AND si.posting_date >= DATE_SUB(
                  CURDATE(),
                  INTERVAL 5 MONTH
              )
            GROUP BY DATE_FORMAT(si.posting_date, '%Y-%m')
            ORDER BY month
        """, as_dict=True)

        monthly_payments = frappe.db.sql("""
            SELECT
                DATE_FORMAT(pe.posting_date, '%Y-%m') AS month,
                COALESCE(SUM(per.allocated_amount), 0) AS encaissements
            FROM `tabPayment Entry Reference` per
            INNER JOIN `tabPayment Entry` pe
                ON pe.name = per.parent
            INNER JOIN `tabSales Invoice` si
                ON si.name = per.reference_name
            INNER JOIN `tabPrestation` p
                ON p.name = si.custom_prestation
            WHERE pe.docstatus = 1
              AND pe.payment_type = 'Receive'
              AND per.reference_doctype = 'Sales Invoice'
              AND si.docstatus = 1
              AND si.custom_prestation IS NOT NULL
              AND si.custom_prestation != ''
              AND pe.posting_date >= DATE_SUB(
                  CURDATE(),
                  INTERVAL 5 MONTH
              )
            GROUP BY DATE_FORMAT(pe.posting_date, '%Y-%m')
            ORDER BY month
        """, as_dict=True)

        payment_map = {
            row.month: float(
                row.encaissements or 0
            )
            for row in monthly_payments
        }

        ca_map = {
            row.month: float(
                row.ca or 0
            )
            for row in monthly
        }

        from datetime import date
        from dateutil.relativedelta import relativedelta

        current_month = date.today().replace(day=1)

        for i in range(5, -1, -1):

            month_date = (
                current_month
                - relativedelta(months=i)
            )

            month_key = month_date.strftime("%Y-%m")

            data["evolution_financiere"].append({
                "mois": month_key,
                "ca": ca_map.get(
                    month_key,
                    0,
                ),
                "encaissements": payment_map.get(
                    month_key,
                    0,
                ),
            })

    return data

