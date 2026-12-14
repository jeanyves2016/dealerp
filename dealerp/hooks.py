app_name = "dealerp"
app_title = "Dealerp"
app_publisher = "Dealtonsite"
app_description = "DealERP Business Suite"
app_email = "info@dealtonsite.ci"
app_license = "agpl-3.0"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "dealerp",
# 		"logo": "/assets/dealerp/logo.png",
# 		"title": "Dealerp",
# 		"route": "/dealerp",
# 		"has_permission": "dealerp.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_js = "/assets/dealerp/js/dealerp.js"

# include js, css files in header of web template
# web_include_css = "/assets/dealerp/css/dealerp.css"
# web_include_js = "/assets/dealerp/js/dealerp.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "dealerp/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include css files in header of desk.html

# include js in page
page_js = {

    "gestion-logistique": "public/js/gestion_logistique.bundle.js",
    "gestion-logistique-dashboard": "public/js/gestion_logistique_dashboard.js",
    "gestion-activite-logistique": "public/js/gestion_activite_logistique.bundle.js",
}

doc_events = {
    "Sales Order": {
        "on_submit": "dealerp.services.sales_order_service.create_or_get_dossier_from_sales_order",
    },
    "Sales Invoice": {
        "validate": "dealerp.sales_invoice_hooks.on_validate",
        "before_update_after_submit": "dealerp.sales_invoice_hooks._block_certified_invoice_change",
        "before_cancel": "dealerp.sales_invoice_hooks.before_cancel_fne_lock",
        "on_submit": "dealerp.sales_invoice_hooks.on_submit",
        "on_cancel": "dealerp.sales_invoice_hooks.on_cancel",
        "on_update_after_submit": "dealerp.sales_invoice_hooks.on_update_after_submit",
        "on_trash": "dealerp.sales_invoice_hooks.on_trash",
    },
    "Payment Entry": {
        "validate": "dealerp.payment_entry_hooks.on_validate",
        "on_submit": "dealerp.payment_entry_hooks.on_submit",
        "on_cancel": "dealerp.payment_entry_hooks.on_cancel",
        "on_update_after_submit": "dealerp.payment_entry_hooks.on_update_after_submit",
        "on_trash": "dealerp.payment_entry_hooks.on_trash",
    },
    "Purchase Invoice": {
        "validate": "dealerp.purchase_invoice_hooks.on_validate",
        "on_submit": "dealerp.purchase_invoice_hooks.on_submit",
        "on_cancel": "dealerp.purchase_invoice_hooks.on_cancel",
        "on_update_after_submit": "dealerp.purchase_invoice_hooks.on_update_after_submit",
        "on_trash": "dealerp.purchase_invoice_hooks.on_trash",
    },
    "Journal Entry": {
        "validate": "dealerp.journal_entry_hooks.validate_journal_entry_dossiers",
        "on_submit": "dealerp.journal_entry_hooks.on_submit",
        "on_cancel": "dealerp.journal_entry_hooks.on_cancel",
        "on_update_after_submit": "dealerp.journal_entry_hooks.on_update_after_submit",
        "on_trash": "dealerp.journal_entry_hooks.on_trash",
    },
}

doctype_js = {
    "Expedition": "public/js/expedition.js",
    "Dossier": "public/js/dossier.js",
    "Prestation": "public/js/prestation.js",
    "Sales Invoice": "public/js/sales_invoice.js",
    "Purchase Invoice": "public/js/purchase_invoice.js",
    "Journal Entry": "public/js/journal_entry.js",
    "Proforma Import": "public/js/proforma_import.js",
}


fixtures = [
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "=", "Task"],
            ["fieldname", "=", "custom_prestation"]
        ]
    },
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "=", "Journal Entry Account"],
            ["fieldname", "in", [
                "custom_dossier",
                "custom_prestation",
                "custom_expedition_shipment"
            ]]
        ]
    },
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "=", "Dossier"],
            ["fieldname", "=", "direct_expense_cost"]
        ]
    }
]

# Custom Gestion Logistique Workspace
# Desactive temporairement : ce JS ne doit pas etre charge globalement
# app_include_js = [
#     "/assets/dealerp/js/gestion_logistique_workspace.bundle.js"
# ]
