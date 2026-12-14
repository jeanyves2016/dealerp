frappe.ui.form.on("Journal Entry", {
    setup(frm) {
        frm.set_query("custom_dossier", "accounts", function(doc, cdt, cdn) {
            const row = locals[cdt][cdn];

            if (row.party_type !== "Customer" || !row.party) {
                return { filters: { name: ["in", []] } };
            }

            return {
                filters: {
                    customer: row.party
                }
            };
        });

        frm.set_query("custom_prestation", "accounts", function(doc, cdt, cdn) {
            const row = locals[cdt][cdn];

            return {
                filters: row.custom_dossier
                    ? { dossier: row.custom_dossier }
                    : { name: ["in", []] }
            };
        });

        frm.set_query("custom_expedition_shipment", "accounts", function(doc, cdt, cdn) {
            const row = locals[cdt][cdn];

            return {
                filters: row.custom_dossier
                    ? { deal_dossier: row.custom_dossier }
                    : { name: ["in", []] }
            };
        });
    }
});

frappe.ui.form.on("Journal Entry Account", {
    party_type(frm, cdt, cdn) {
        clear_business_links(cdt, cdn);
    },

    party(frm, cdt, cdn) {
        clear_business_links(cdt, cdn);
    },

    custom_dossier(frm, cdt, cdn) {
        frappe.model.set_value(cdt, cdn, "custom_prestation", "");
        frappe.model.set_value(cdt, cdn, "custom_expedition_shipment", "");
    }
});

function clear_business_links(cdt, cdn) {
    frappe.model.set_value(cdt, cdn, "custom_dossier", "");
    frappe.model.set_value(cdt, cdn, "custom_prestation", "");
    frappe.model.set_value(cdt, cdn, "custom_expedition_shipment", "");
}
