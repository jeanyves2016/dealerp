frappe.ui.form.on("Proforma Import", {
    refresh(frm) {
        update_total_after_discount(frm);
        frm.add_custom_button(__("Extraire le texte du PDF"), async () => {
            if (!frm.doc.proforma_pdf) {
                frappe.msgprint(__("Joignez d’abord le PDF de la proforma."));
                return;
            }
            const r = await frm.call("extract_pdf_text");
            const d = (r && r.message) || {};
            for (const field of [
                "extracted_text", "proforma_reference", "customer_ncc",
                "customer_name_from_pdf", "customer", "proforma_date",
                "discount_amount", "vat_detection_status",
                "detected_vat_rate", "detected_vat_amount"
            ]) {
                if (d[field] !== undefined && d[field] !== null) {
                    await frm.set_value(field, d[field]);
                }
            }
            if (Array.isArray(d.items) && d.items.length) {
                frm.clear_table("items");
                for (const row of d.items) {
                    const child = frm.add_child("items");
                    child.item_code = row.item_code;
                    child.description = row.description;
                    child.qty = row.qty;
                    child.rate = row.rate;
                    child.amount = row.amount;
                }
                frm.refresh_field("items");
                update_total_after_discount(frm);
            }

            if (Array.isArray(d.missing_item_rows) && d.missing_item_rows.length) {
                frappe.msgprint(
                    __("Certaines lignes n'ont pas pu être analysées : {0}", [
                        d.missing_item_rows.join(", ")
                    ])
                );
            }

            frappe.show_alert({
                message: __("Extraction terminée. Vérifiez les articles, quantités, prix et remise."),
                indicator: "green"
            });
        });

        frm.add_custom_button(__("Rechercher le client par NCC"), async () => {
            const r = await frm.call("find_customer");
            if (r && r.message && r.message.customer) {
                await frm.set_value("customer", r.message.customer);
            }
        });

        if (!frm.is_new() && frm.doc.sales_order) {
            frm.add_custom_button(__("Ouvrir la commande"), () => {
                frappe.set_route("Form", "Sales Order", frm.doc.sales_order);
            });
        }

        if (!frm.is_new() && !frm.doc.sales_order) {
            frm.add_custom_button(__("Créer la commande en brouillon"), async () => {
                await frm.save();
                const result = await frm.call("create_sales_order_draft");
                if (result && result.message && result.message.sales_order) {
                    frappe.msgprint({
                        title: __("Commande créée en brouillon"),
                        indicator: "green",
                        message: result.message.message
                    });
                    frm.reload_doc();
                }
            }).addClass("btn-primary");
        }

        frm.set_intro(
            __("Vérifiez manuellement le PDF et les montants. La commande reste en brouillon jusqu’à sa soumission."),
            "blue"
        );
    },

    customer_accepted(frm) {
        frm.toggle_reqd("acceptance_date", !!frm.doc.customer_accepted);
        if (!frm.doc.customer_accepted) {
            frm.set_value("acceptance_date", "");
        }
    },

    discount_amount(frm) {
        update_total_after_discount(frm);
    },

    validate(frm) {
        if (frm.doc.customer_accepted && !frm.doc.acceptance_date) {
            frappe.throw(__("Renseignez la date d’acceptation."));
        }
    }
});


function update_total_after_discount(frm) {
    const total = (frm.doc.items || []).reduce(
        (sum, row) => sum + (flt(row.qty) * flt(row.rate)),
        0
    );
    frm.set_value(
        "total_after_discount",
        Math.max(0, total - flt(frm.doc.discount_amount))
    );
}

frappe.ui.form.on("Proforma Import Item", {
    qty(frm) {
        update_total_after_discount(frm);
    },
    rate(frm) {
        update_total_after_discount(frm);
    }
});
