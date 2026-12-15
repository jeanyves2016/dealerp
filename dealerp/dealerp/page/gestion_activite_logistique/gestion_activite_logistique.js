frappe.pages["gestion-activite-logistique"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __("Gestion Activité Logistique"),
        single_column: true
    });

    const body = $(page.body);

    body.html(`
        <style>
            .deal-log-page {
                padding: 24px 28px 40px;
                background: #f8fafc;
                min-height: calc(100vh - 120px);
            }

            .deal-log-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 20px;
                margin-bottom: 24px;
            }

            .deal-log-title {
                margin: 0;
                font-size: 24px;
                font-weight: 700;
                color: #1f2937;
            }

            .deal-log-subtitle {
                margin-top: 5px;
                color: #6b7280;
                font-size: 13px;
            }

            .deal-log-status {
                display: inline-flex;
                align-items: center;
                gap: 7px;
                padding: 7px 12px;
                border-radius: 20px;
                background: #ecfdf5;
                color: #047857;
                font-size: 12px;
                font-weight: 600;
            }

            .deal-log-status-dot {
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background: #10b981;
            }

            .deal-kpi-grid {
                display: grid;
                grid-template-columns: repeat(5, minmax(0, 1fr));
                gap: 14px;
                margin-bottom: 24px;
            }

            .deal-kpi {
                background: #fff;
                border: 1px solid #e5e7eb;
                border-radius: 10px;
                padding: 18px;
                box-shadow: 0 1px 2px rgba(0,0,0,.03);
                cursor: pointer;
                transition: transform .15s ease, box-shadow .15s ease;
            }

            .deal-kpi:hover {
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(0,0,0,.07);
            }

            .deal-kpi-label {
                color: #6b7280;
                font-size: 12px;
                margin-bottom: 8px;
            }

            .deal-kpi-value {
                color: #111827;
                font-size: 27px;
                line-height: 1;
                font-weight: 700;
            }

            .deal-kpi-danger .deal-kpi-value {
                color: #dc2626;
            }

            .deal-section {
                background: #fff;
                border: 1px solid #e5e7eb;
                border-radius: 10px;
                margin-bottom: 20px;
                overflow: hidden;
            }

            .deal-section-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 16px 18px;
                border-bottom: 1px solid #eef0f2;
            }

            .deal-section-title {
                margin: 0;
                font-size: 15px;
                font-weight: 700;
                color: #1f2937;
            }

            .deal-section-link {
                font-size: 12px;
                color: #2563eb;
                cursor: pointer;
            }

            .deal-table {
                width: 100%;
                border-collapse: collapse;
            }

            .deal-table th {
                background: #f8fafc;
                color: #6b7280;
                font-size: 11px;
                font-weight: 600;
                text-align: left;
                padding: 11px 16px;
                border-bottom: 1px solid #eef0f2;
            }

            .deal-table td {
                padding: 12px 16px;
                font-size: 12px;
                color: #374151;
                border-bottom: 1px solid #f1f3f5;
            }

            .deal-table tr:last-child td {
                border-bottom: 0;
            }

            .deal-table .deal-link {
                color: #2563eb;
                cursor: pointer;
                font-weight: 600;
            }

            .deal-status {
                display: inline-block;
                padding: 4px 8px;
                border-radius: 12px;
                background: #f3f4f6;
                color: #4b5563;
                font-size: 11px;
            }

            .deal-status-open {
                background: #eff6ff;
                color: #1d4ed8;
            }

            .deal-status-complete {
                background: #ecfdf5;
                color: #047857;
            }

            .deal-status-danger {
                background: #fef2f2;
                color: #b91c1c;
            }

            .deal-two-columns {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
            }

            .deal-quick-grid {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 10px;
                padding: 16px;
            }

            .deal-quick-action {
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                padding: 14px;
                background: #fff;
                cursor: pointer;
                transition: background .15s ease, border-color .15s ease;
            }

            .deal-quick-action:hover {
                background: #f8fafc;
                border-color: #d1d5db;
            }

            .deal-quick-icon {
                margin-bottom: 7px;
                color: #4b5563;
            }

            .deal-quick-title {
                font-size: 12px;
                font-weight: 600;
                color: #374151;
            }

            .deal-empty {
                padding: 30px;
                text-align: center;
                color: #9ca3af;
                font-size: 12px;
            }

            .deal-loading {
                padding: 45px;
                text-align: center;
                color: #6b7280;
            }

            @media (max-width: 1100px) {
                .deal-kpi-grid {
                    grid-template-columns: repeat(3, 1fr);
                }
            }

            @media (max-width: 800px) {
                .deal-kpi-grid,
                .deal-two-columns,
                .deal-quick-grid {
                    grid-template-columns: 1fr;
                }
            }
        </style>

        <div class="deal-log-page">
            <div class="deal-log-header">
                <div>
                    <h1 class="deal-log-title">Gestion Activité Logistique</h1>
                    <div class="deal-log-subtitle">
                        Pilotage des opérations logistiques
                    </div>
                </div>

                <div class="deal-log-status">
                    <span class="deal-log-status-dot"></span>
                    Système opérationnel
                </div>
            </div>

            <div class="deal-kpi-grid">
                <div class="deal-kpi" data-route="Dossier">
                    <div class="deal-kpi-label">Dossiers en cours</div>
                    <div class="deal-kpi-value" id="deal-kpi-dossiers">—</div>
                </div>

                <div class="deal-kpi" data-route="Expedition">
                    <div class="deal-kpi-label">Expéditions</div>
                    <div class="deal-kpi-value" id="deal-kpi-expeditions">—</div>
                </div>

                <div class="deal-kpi" data-route="Prestation">
                    <div class="deal-kpi-label">Prestations</div>
                    <div class="deal-kpi-value" id="deal-kpi-prestations">—</div>
                </div>

                <div class="deal-kpi" data-route="Task">
                    <div class="deal-kpi-label">Tâches</div>
                    <div class="deal-kpi-value" id="deal-kpi-taches">—</div>
                </div>

                <div class="deal-kpi deal-kpi-danger" data-route="Task">
                    <div class="deal-kpi-label">Tâches en retard</div>
                    <div class="deal-kpi-value" id="deal-kpi-retard">—</div>
                </div>
            </div>

            <div class="deal-two-columns">

                <div class="deal-section">
                    <div class="deal-section-header">
                        <h2 class="deal-section-title">Dossiers récents</h2>
                        <span class="deal-section-link" data-route="Dossier">
                            Voir tous les dossiers
                        </span>
                    </div>

                    <div id="deal-dossiers-list">
                        <div class="deal-loading">Chargement...</div>
                    </div>
                </div>

                <div class="deal-section">
                    <div class="deal-section-header">
                        <h2 class="deal-section-title">Expéditions récentes</h2>
                        <span class="deal-section-link" data-route="Expedition">
                            Voir toutes les expéditions
                        </span>
                    </div>

                    <div id="deal-expeditions-list">
                        <div class="deal-loading">Chargement...</div>
                    </div>
                </div>

            </div>

            <div class="deal-section">
                <div class="deal-section-header">
                    <h2 class="deal-section-title">Actions rapides</h2>
                </div>

                <div class="deal-quick-grid">

                    <div class="deal-quick-action" data-route="Dossier">
                        <div class="deal-quick-icon">
                            <i class="fa fa-folder-open"></i>
                        </div>
                        <div class="deal-quick-title">Nouveau dossier</div>
                    </div>

                    <div class="deal-quick-action" data-route="Expedition">
                        <div class="deal-quick-icon">
                            <i class="fa fa-truck"></i>
                        </div>
                        <div class="deal-quick-title">Nouvelle expédition</div>
                    </div>

                    <div class="deal-quick-action" data-route="Prestation">
                        <div class="deal-quick-icon">
                            <i class="fa fa-list"></i>
                        </div>
                        <div class="deal-quick-title">Nouvelle prestation</div>
                    </div>

                    <div class="deal-quick-action" data-route="Task">
                        <div class="deal-quick-icon">
                            <i class="fa fa-check-square-o"></i>
                        </div>
                        <div class="deal-quick-title">Nouvelle tâche</div>
                    </div>

                    <div class="deal-quick-action" data-route="Customer">
                        <div class="deal-quick-icon">
                            <i class="fa fa-users"></i>
                        </div>
                        <div class="deal-quick-title">Clients</div>
                    </div>

                    <div class="deal-quick-action" data-route="Sales Invoice">
                        <div class="deal-quick-icon">
                            <i class="fa fa-file-text-o"></i>
                        </div>
                        <div class="deal-quick-title">Factures clients</div>
                    </div>


                    <div class="deal-quick-action deal-habilitation-action" data-habilitation="dashboard_logistique" data-route="gestion-logistique-dashboard">
                        <div class="deal-quick-icon">
                            <i class="fa fa-dashboard"></i>
                        </div>
                        <div class="deal-quick-title">Dashboard Logistique</div>
                    </div>


                </div>
            </div>

            <div id="deal-finance-section"></div>
        </div>
    `);

    function route_to(doctype, is_new = false) {
        if (is_new) {
            frappe.new_doc(doctype);
        } else {
            frappe.set_route("List", doctype);
        }
    }

    body.find("[data-route]").on("click", function () {
        const doctype = $(this).attr("data-route");
        if (doctype) {
            route_to(doctype);
        }
    });

    function render_dossiers(items) {
        const target = body.find("#deal-dossiers-list");

        if (!items || !items.length) {
            target.html(`<div class="deal-empty">Aucun dossier récent.</div>`);
            return;
        }

        let html = `
            <table class="deal-table">
                <thead>
                    <tr>
                        <th>Dossier</th>
                        <th>Client</th>
                        <th>Statut</th>
                    </tr>
                </thead>
                <tbody>
        `;

        items.slice(0, 6).forEach(item => {
            const name = item.name || item.dossier_number || "—";
            const client = item.customer || item.custom_client || "—";
            const status = item.status || item.workflow_state || "—";

            html += `
                <tr>
                    <td>
                        <span class="deal-link" data-name="${frappe.utils.escape_html(name)}">
                            ${frappe.utils.escape_html(name)}
                        </span>
                    </td>
                    <td>${frappe.utils.escape_html(client)}</td>
                    <td><span class="deal-status">${frappe.utils.escape_html(status)}</span></td>
                </tr>
            `;
        });

        html += `</tbody></table>`;
        target.html(html);

        target.find("[data-name]").on("click", function () {
            frappe.set_route("Form", "Dossier", $(this).attr("data-name"));
        });
    }

    function render_expeditions(items) {
        const target = body.find("#deal-expeditions-list");

        if (!items || !items.length) {
            target.html(`<div class="deal-empty">Aucune expédition récente.</div>`);
            return;
        }

        let html = `
            <table class="deal-table">
                <thead>
                    <tr>
                        <th>Expédition</th>
                        <th>Client</th>
                        <th>Statut</th>
                    </tr>
                </thead>
                <tbody>
        `;

        items.slice(0, 6).forEach(item => {
            const name = item.name || "—";
            const client = item.customer || item.custom_client || "—";
            const status = item.status || item.workflow_state || "—";

            html += `
                <tr>
                    <td>
                        <span class="deal-link" data-name="${frappe.utils.escape_html(name)}">
                            ${frappe.utils.escape_html(name)}
                        </span>
                    </td>
                    <td>${frappe.utils.escape_html(client)}</td>
                    <td><span class="deal-status">${frappe.utils.escape_html(status)}</span></td>
                </tr>
            `;
        });

        html += `</tbody></table>`;
        target.html(html);

        target.find("[data-name]").on("click", function () {
            frappe.set_route("Form", "Expedition", $(this).attr("data-name"));
        });
    }

    function load_dashboard() {
        frappe.call({
            method: "dealerp.api.dashboard.get_dashboard_data",

            callback: function (response) {
                const data = response.message || {};

                body.find("#deal-kpi-dossiers").text(data.dossiers || 0);
                body.find("#deal-kpi-expeditions").text(data.expeditions || 0);
                body.find("#deal-kpi-prestations").text(data.prestations || 0);
                body.find("#deal-kpi-taches").text(data.taches || 0);
                body.find("#deal-kpi-retard").text(data.taches_en_retard || 0);

                render_dossiers(data.dossiers_recents || []);
                render_expeditions(data.expeditions_recentes || []);

                if (data.can_view_financial) {
                    render_finance(data);
                }
            },

            error: function () {
                body.find("#deal-dossiers-list").html(
                    `<div class="deal-empty">Impossible de charger les données.</div>`
                );

                body.find("#deal-expeditions-list").html(
                    `<div class="deal-empty">Impossible de charger les données.</div>`
                );
            }
        });
    }

    function render_finance(data) {
        const section = body.find("#deal-finance-section");

        section.html(`
            <div class="deal-section">
                <div class="deal-section-header">
                    <h2 class="deal-section-title">Finance</h2>
                    <span class="deal-section-link" data-route="Sales Invoice">
                        Voir les factures
                    </span>
                </div>

                <div style="padding:18px; display:grid; grid-template-columns:repeat(3,1fr); gap:14px;">
                    <div>
                        <div class="deal-kpi-label">Factures clients</div>
                        <div class="deal-kpi-value" style="font-size:22px;">
                            ${data.factures_clients || 0}
                        </div>
                    </div>

                    <div>
                        <div class="deal-kpi-label">Factures fournisseurs</div>
                        <div class="deal-kpi-value" style="font-size:22px;">
                            ${data.factures_fournisseurs || 0}
                        </div>
                    </div>

                    <div>
                        <div class="deal-kpi-label">Paiements</div>
                        <div class="deal-kpi-value" style="font-size:22px;">
                            ${data.paiements || 0}
                        </div>
                    </div>
                </div>
            </div>
        `);

        section.find("[data-route]").on("click", function () {
            route_to($(this).attr("data-route"));
        });
    }

    frappe.call({
        method: "dealerp.api.dealerp_v1_habilitations.get_my_habilitations",
        callback: function (r) {
            const habilitations = r.message || {};

            body.find("[data-habilitation]").each(function () {
                const card = $(this);
                const permission = card.attr("data-habilitation");

                if (!habilitations[permission]) {
                    card.remove();
                }
            });
        }
    });

    load_dashboard();
};
