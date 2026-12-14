frappe.pages["gestion-activite-logistique"] = {

    on_page_load(wrapper) {

        const page = frappe.ui.make_app_page({
            parent: wrapper,
            title: __("Gestion Activité Logistique"),
            single_column: true
        });

        wrapper.dealerp_gestion_activite_logistique_page = page;

        render_gestion_activite_logistique(page);
    },

    refresh(wrapper) {

        const page = wrapper.dealerp_gestion_activite_logistique_page;

        if (!page) {
            return;
        }

        render_gestion_activite_logistique(page);
    }
};


function render_gestion_activite_logistique(page) {

    const $container = $(page.body);

    $container.empty();

    const html = `
        <div style="padding: 20px;">

            <div style="
                margin-bottom: 25px;
                padding: 25px;
                border-radius: 12px;
                background: #f8f9fa;
                border: 1px solid #e5e7eb;
            ">
                <h2 style="margin-top: 0;">
                    Gestion Activité Logistique
                </h2>

                <p style="margin-bottom: 0; color: #6b7280;">
                    Nouvelle page logistique indépendante.
                </p>
            </div>


            <div class="row">

                <div class="col-md-4">
                    <div style="
                        padding: 20px;
                        border: 1px solid #e5e7eb;
                        border-radius: 10px;
                        margin-bottom: 20px;
                    ">
                        <h4>Activités</h4>
                        <p style="color: #6b7280;">
                            Suivi des activités logistiques.
                        </p>

                        <button
                            class="btn btn-primary"
                            id="btn-activites">
                            Ouvrir
                        </button>
                    </div>
                </div>


                <div class="col-md-4">
                    <div style="
                        padding: 20px;
                        border: 1px solid #e5e7eb;
                        border-radius: 10px;
                        margin-bottom: 20px;
                    ">
                        <h4>Dossiers</h4>
                        <p style="color: #6b7280;">
                            Accès aux dossiers logistiques.
                        </p>

                        <button
                            class="btn btn-primary"
                            id="btn-dossiers">
                            Ouvrir
                        </button>
                    </div>
                </div>


                <div class="col-md-4">
                    <div style="
                        padding: 20px;
                        border: 1px solid #e5e7eb;
                        border-radius: 10px;
                        margin-bottom: 20px;
                    ">
                        <h4>Suivi</h4>
                        <p style="color: #6b7280;">
                            Suivi des opérations logistiques.
                        </p>

                        <button
                            class="btn btn-primary"
                            id="btn-suivi">
                            Ouvrir
                        </button>
                    </div>
                </div>

            </div>


            <div
                id="logistique-message"
                style="
                    margin-top: 10px;
                    padding: 15px;
                    border-radius: 8px;
                    background: #f8f9fa;
                    color: #6b7280;
                "
            >
                Page chargée correctement.
            </div>

        </div>
    `;

    $container.html(html);


    $("#btn-activites").on("click", function () {

        frappe.show_alert({
            message: __("Module Activités"),
            indicator: "blue"
        });

    });


    $("#btn-dossiers").on("click", function () {

        frappe.show_alert({
            message: __("Module Dossiers"),
            indicator: "blue"
        });

    });


    $("#btn-suivi").on("click", function () {

        frappe.show_alert({
            message: __("Module Suivi"),
            indicator: "blue"
        });

    });
}
