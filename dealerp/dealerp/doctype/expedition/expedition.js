frappe.ui.form.on("Expedition", {

    refresh(frm) {

        if (frm.is_new()) {
            return;
        }

        // --------------------------------------------------
        // HABILITATION REPORTING FINANCIER
        // --------------------------------------------------

        frappe.call({
            method:
                "dealerp.api.dealerp_v1_habilitations.get_my_habilitations",

            async: false,

            callback(r) {

                const hab = r.message || {};

                const can_view_financial =
                    Boolean(hab.reporting_financier);

                console.log(
                    "[DEALERP EXPEDITION] Reporting financier autorisé :",
                    can_view_financial
                );

                // --------------------------------------------------
                // SECURITE AFFICHAGE FINANCIER
                // --------------------------------------------------

                const financial_fields = [
                    "finance_section",
                    "estimated_revenue",
                    "invoiced_revenue",
                    "total_cost",
                    "estimated_margin",
                    "actual_margin",
                    "profitability_percent",
                    "collected_revenue",
                    "outstanding_revenue",
                    "collection_percent",
                    "sales_invoices_html",
                    "purchase_invoices_html",
                    "payments_html"
                ];

                financial_fields.forEach(fieldname => {

                    if (frm.fields_dict[fieldname]) {
                        frm.set_df_property(
                            fieldname,
                            "hidden",
                            !can_view_financial
                        );
                    }

                });

                // --------------------------------------------------
                // FINANCE
                // --------------------------------------------------

                if (!can_view_financial) {
                    return;
                }

                frm.add_custom_button(
                    __("Facture Client"),
                    () => {

                        if (!frm.doc.deal_dossier) {
                            frappe.msgprint(
                                __("Cette expédition n'est rattachée à aucun Dossier.")
                            );
                            return;
                        }

                        frappe.new_doc("Sales Invoice", {
                            customer: frm.doc.custom_client,
                            custom_dossier: frm.doc.deal_dossier,
                            custom_expedition_shipment: frm.doc.name
                        });

                    },
                    __("Finance")
                );

            }
        });
    }
});
