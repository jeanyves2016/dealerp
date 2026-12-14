frappe.ui.form.on("Sales Invoice", {
    refresh(frm) {
        update_invoice_reference_state(frm);
        add_honoraires_button(frm);
        add_fne_diagnostic_button(frm);
        add_fne_certification_button(frm);
    },

    custom_expedition_shipment(frm) {
        update_invoice_reference_state(frm);
        add_honoraires_button(frm);
    },

    custom_prestation(frm) {
        update_invoice_reference_state(frm);
        add_honoraires_button(frm);
    }
});


function update_invoice_reference_state(frm) {

    const expedition = frm.doc.custom_expedition_shipment;
    const prestation = frm.doc.custom_prestation;

    if (expedition && !prestation) {

        frm.toggle_enable("custom_expedition_shipment", true);
        frm.toggle_enable("custom_prestation", false);

    } else if (prestation && !expedition) {

        frm.toggle_enable("custom_expedition_shipment", false);
        frm.toggle_enable("custom_prestation", true);

    } else {

        frm.toggle_enable("custom_expedition_shipment", true);
        frm.toggle_enable("custom_prestation", true);
    }
}


function add_honoraires_button(frm) {

    if (frm.is_new() || frm.doc.docstatus !== 0) {
        return;
    }

    frm.remove_custom_button("Calculer les honoraires");

    if (!frm.doc.custom_prestation) {
        return;
    }

    frm.add_custom_button(
        "Calculer les honoraires",
        function () {

            frappe.call({
                method: "dealerp.services.billing_rule_service.calculate_honoraires",
                args: {
                    base_type: "Prestation",
                    base_name: frm.doc.custom_prestation
                },
                freeze: true,
                freeze_message: "Calcul des honoraires...",
                callback: function (r) {

                    if (!r.message || !r.message.length) {
                        frappe.msgprint(
                            "Aucun honoraire applicable pour cette Prestation."
                        );
                        return;
                    }

                    let added = 0;
                    let promises = [];

                    r.message.forEach(function (ligne) {

                        const already_exists = frm.doc.items.some(
                            row =>
                                row.item_code === ligne.item_code &&
                                row.rate === ligne.rate &&
                                row.custom_deal_billing_rule === ligne.billing_rule
                        );

                        if (already_exists) {
                            return;
                        }

                        let row = frm.add_child("items");

                        let promise = frappe.model.set_value(
                            row.doctype,
                            row.name,
                            "item_code",
                            ligne.item_code
                        ).then(function () {
                            return frappe.model.set_value(
                                row.doctype,
                                row.name,
                                "qty",
                                ligne.qty
                            );
                        }).then(function () {
                            return frappe.model.set_value(
                                row.doctype,
                                row.name,
                                "rate",
                                ligne.rate
                            );
                        }).then(function () {
                            return frappe.model.set_value(
                                row.doctype,
                                row.name,
                                "custom_deal_billing_rule",
                                ligne.billing_rule
                            );
                        }).then(function () {
                            added++;
                        });

                        promises.push(promise);
                    });

                    Promise.all(promises).then(function () {

                        frm.refresh_field("items");

                        if (added === 0) {
                            frappe.msgprint(
                                "Les honoraires applicables sont déjà présents dans la facture."
                            );
                            return;
                        }

                        frappe.show_alert({
                            message: "Honoraire(s) ajouté(s) à la facture. Enregistrez la facture pour créer les lignes de prestation.",
                            indicator: "green"
                        });
                    });
                }
            });
        }
    );
}


function add_fne_diagnostic_button(frm) {
    if (frm.is_new()) {
        return;
    }

    frm.remove_custom_button("Vérifier configuration FNE");

    frm.add_custom_button("Vérifier configuration FNE", function () {
        frappe.call({
            method: "dealerp.api.fne.get_configuration_status",
            freeze: true,
            freeze_message: "Vérification de la configuration FNE...",
            callback: function (r) {
                if (!r.message) {
                    frappe.msgprint("Impossible de lire la configuration FNE.");
                    return;
                }

                const c = r.message;
                frappe.msgprint({
                    title: "Diagnostic FNE",
                    indicator: c.ready_to_send ? "green" : "orange",
                    message: [
                        "<b>Environnement :</b> " + frappe.utils.escape_html(String(c.environment)),
                        "<b>URL configurée :</b> " + (c.url_configured ? "Oui" : "Non"),
                        "<b>Endpoint TEST reconnu :</b> " + (c.url_is_test_endpoint ? "Oui" : "Non"),
                        "<b>HTTPS :</b> " + (c.https_enabled ? "Oui" : "Non (HTTP réservé à l'endpoint TEST autorisé)"),
                        "<b>Clé API présente :</b> " + (c.api_key_configured ? "Oui" : "Non"),
                        "<b>Activation TEST :</b> " + (c.test_sending_enabled ? "Oui" : "Non"),
                        "<b>NCC configuré :</b> " + (c.fne_ncc_configured ? "Oui" : "Non"),
                        "<b>Établissement configuré :</b> " + (c.establishment_configured ? "Oui" : "Non"),
                        "<b>Point de vente configuré :</b> " + (c.point_of_sale_configured ? "Oui" : "Non"),
                        "<b>Prêt pour un envoi TEST :</b> " + (c.ready_to_send ? "Oui" : "Non"),
                        "<br>" + frappe.utils.escape_html(c.message || "")
                    ].join("<br>")
                });
            }
        });
    });
}


function add_fne_certification_button(frm) {
    frm.remove_custom_button("Certifier FNE");

    if (
        frm.is_new() ||
        frm.doc.docstatus !== 1 ||
        ["Certifiée", "En attente"].includes(frm.doc.custom_fne_status)
    ) {
        return;
    }

    frm.add_custom_button("Certifier FNE", function () {
        frappe.confirm(
            "Confirmez-vous la transmission de cette facture à la FNE de test ?",
            function () {
                frappe.call({
                    method: "dealerp.api.fne.send_test_invoice",
                    args: { invoice_name: frm.doc.name },
                    freeze: true,
                    freeze_message: "Transmission FNE en cours...",
                    callback: function (r) {
                        if (r.exc || !r.message) {
                            frappe.msgprint("Résultat non confirmé. Consultez les journaux avant toute nouvelle tentative.");
                            frm.reload_doc();
                            return;
                        }

                        const result = r.message;

                        if (result.certification_status === "Certifiée") {
                            frappe.show_alert({
                                message: "Réponse FNE positive.",
                                indicator: "green"
                            });
                        } else if (result.certification_status === "En attente") {
                            frappe.msgprint({
                                title: "Vérification nécessaire",
                                indicator: "orange",
                                message: "Ne relancez pas l’envoi avant vérification auprès de la FNE."
                            });
                        } else {
                            frappe.msgprint({
                                title: "Résultat FNE",
                                indicator: "orange",
                                message: (result.errors || ["Envoi non effectué."]).join("<br>")
                            });
                        }

                        frm.reload_doc();
                    }
                });
            }
        );
    });
}
