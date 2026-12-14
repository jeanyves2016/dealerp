frappe.ui.form.on("Dossier", {

    refresh(frm) {

        // --------------------------------------------------
        // HABILITATION REPORTING FINANCIER
        // --------------------------------------------------

        frappe.call({
            method: "dealerp.api.dealerp_v1_habilitations.get_my_habilitations",

            callback(r) {

                const hab = r.message || {};

                const can_view_financial = Boolean(
                    hab.reporting_financier
                );

                console.log(
                    "[DEALERP DOSSIER] Reporting financier :",
                    can_view_financial
                );

                // --------------------------------------------------
                // CHAMPS FINANCIERS DU FORMULAIRE DOSSIER
                // --------------------------------------------------

                const financial_fields = [
                    "financial_section",
                    "invoiced_revenue",
                    "collected_revenue",
                    "outstanding_revenue",
                    "total_cost",
                    "paid_cost",
                    "custom_column_break_financial",
                    "sales_invoice_count",
                    "purchase_invoice_count",
                    "actual_margin",
                    "outstanding_cost",
                    "profitability_percent"
                ];

                financial_fields.forEach(fieldname => {

                    if (frm.fields_dict[fieldname]) {

                        frm.toggle_display(
                            fieldname,
                            can_view_financial
                        );

                    }

                });

            }
        });

    }

});
