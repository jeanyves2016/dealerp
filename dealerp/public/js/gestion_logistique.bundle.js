frappe.pages["gestion-logistique"] = {
    on_page_load(wrapper) {
        frappe.set_route("gestion-activite-logistique");
    },

    refresh(wrapper) {
        frappe.set_route("gestion-activite-logistique");
    }
};
