(() => {
    const STYLE_ID = "dealerp-gestion-logistique-style";

    function inject_css() {
        if (document.getElementById(STYLE_ID)) return;

        const style = document.createElement("style");
        style.id = STYLE_ID;

        style.textContent = `
            /*
             * Conteneur principal du dashboard.
             * Le dashboard est inséré comme enfant dédié du Workspace
             * et doit reprendre toute la largeur disponible.
             */
            .layout-main-section > .dealerp-gl-dashboard {
                display: block !important;
                width: 100% !important;
                max-width: none !important;
                min-width: 0 !important;
                box-sizing: border-box !important;
                padding: 8px 4px 32px !important;
                margin: 0 !important;
                position: relative !important;
                clear: both !important;
            }

            .dealerp-gl-dashboard {
                display: block;
                width: 100%;
                max-width: none;
                min-width: 0;
                box-sizing: border-box;
                padding: 8px 4px 32px;
            }

            .dealerp-gl-grid {
                display: grid !important;
                width: 100% !important;
                max-width: none !important;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 18px;
                align-items: stretch;
                box-sizing: border-box;
            }

            .dealerp-gl-card {
                display: block !important;
                width: 100% !important;
                min-width: 0 !important;
                box-sizing: border-box !important;
                background: var(--card-bg, #fff);
                border: 1px solid var(--border-color, #e5e7eb);
                border-radius: 12px;
                padding: 20px;
                min-height: 280px;
            }

            .dealerp-gl-card-title {
                display: flex;
                align-items: center;
                gap: 10px;
                margin-bottom: 18px;
                font-size: 17px;
                font-weight: 600;
                color: var(--text-color, #171717);
            }

            .dealerp-gl-card-title .icon {
                color: var(--text-muted, #6b7280);
            }

            .dealerp-gl-links {
                display: flex;
                flex-direction: column;
                gap: 6px;
            }

            .dealerp-gl-link {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                padding: 10px 8px;
                border-radius: 8px;
                color: var(--text-color, #171717);
                text-decoration: none;
                cursor: pointer;
                transition: background .15s ease;
            }

            .dealerp-gl-link:hover {
                background: var(--subtle-fg, #f5f5f5);
            }

            .dealerp-gl-link-left {
                display: flex;
                align-items: center;
                gap: 10px;
                min-width: 0;
            }

            .dealerp-gl-link-icon {
                color: var(--text-muted, #737373);
                flex-shrink: 0;
            }

            .dealerp-gl-link-label {
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }

            .dealerp-gl-count {
                min-width: 28px;
                height: 24px;
                padding: 0 8px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                border-radius: 999px;
                background: var(--subtle-fg, #f3f4f6);
                color: var(--text-muted, #525252);
                font-size: 12px;
                font-weight: 600;
                flex-shrink: 0;
            }

            @media (max-width: 900px) {
                .dealerp-gl-grid {
                    grid-template-columns: 1fr;
                }

                .dealerp-gl-card {
                    min-height: auto;
                }
            }
        `;

        document.head.appendChild(style);
    }

    function create_card(title, icon, items) {
        const card = document.createElement("div");
        card.className = "dealerp-gl-card";

        const title_el = document.createElement("div");
        title_el.className = "dealerp-gl-card-title";

        title_el.innerHTML = `
            <span class="icon">${frappe.utils.icon(icon, "md")}</span>
            <span>${frappe.utils.escape_html(title)}</span>
        `;

        card.appendChild(title_el);

        const links = document.createElement("div");
        links.className = "dealerp-gl-links";

        items.forEach(item => {
            const link = document.createElement("div");
            link.className = "dealerp-gl-link";

            link.innerHTML = `
                <span class="dealerp-gl-link-left">
                    <span class="dealerp-gl-link-icon">
                        ${frappe.utils.icon(item.icon || "arrow-right", "sm")}
                    </span>
                    <span class="dealerp-gl-link-label">
                        ${frappe.utils.escape_html(item.label)}
                    </span>
                </span>
                ${
                    item.count !== undefined && item.count !== null
                        ? `<span class="dealerp-gl-count">${item.count}</span>`
                        : ""
                }
            `;

            link.addEventListener("click", () => {
                frappe.set_route(item.route);
            });

            links.appendChild(link);
        });

        card.appendChild(links);

        return card;
    }

    function dealerp_is_logistique_route() {
        /*
         * MODE TEST :
         * Une seule source de verite = URL reelle du navigateur.
         *
         * Cela evite qu'une ancienne route Frappe conservee en SPA
         * provoque l'affichage du dashboard sur une autre page.
         */
        try {
            const path = String(
                window.location.pathname || ""
            )
                .replace(/\/+$/, "")
                .toLowerCase();

            return path === "/app/gestion-logistique-test";
        } catch (e) {
            return false;
        }
    }

    function dealerp_restore_workspace() {
        /*
         * Frappe peut conserver plusieurs pages Workspace
         * temporairement dans le DOM.
         *
         * On ne nettoie donc plus uniquement le premier
         * .layout-main-section.
         *
         * On supprime TOUS les dashboards DEALERP.
         */
        document
            .querySelectorAll(".dealerp-gl-dashboard")
            .forEach(function (dashboard) {
                dashboard.remove();
            });

        /*
         * Restauration du contenu standard des Workspaces.
         */
        document
            .querySelectorAll(".editor-js-container")
            .forEach(function (editor) {
                editor.style.display = "";
            });

        document
            .querySelectorAll(".workspace-footer")
            .forEach(function (footer) {
                footer.style.display = "";
            });
    }

    function render(habilitations) {
        if (!dealerp_is_logistique_route()) {
            return;
        }

        const workspace = document.querySelector(".layout-main-section");

        if (!workspace) {
            return;
        }

        /*
         * IMPORTANT :
         * On ne vide plus jamais layout-main-section.
         *
         * Frappe garde ainsi son Workspace intact.
         */
        const editor = workspace.querySelector(".editor-js-container");
        const footer = workspace.querySelector(".workspace-footer");

        /*
         * Masquage uniquement du contenu standard du Workspace
         * lorsque nous sommes sur Gestion Logistique.
         */
        if (editor) {
            editor.style.display = "none";
        }

        if (footer) {
            footer.style.display = "none";
        }

        /*
         * Notre dashboard est un conteneur frère du Workspace
         * Frappe et non un remplacement destructif.
         */
        let container = workspace.querySelector(".dealerp-gl-dashboard");

        if (!container) {
            container = document.createElement("div");
            container.className = "dealerp-gl-dashboard";

            /*
             * Le dashboard doit etre place dans la zone principale
             * du Workspace, juste apres le contenu Frappe masque.
             * On evite le footer qui peut imposer une structure visuelle
             * differente.
             */
            if (editor && editor.parentNode === workspace) {
                editor.insertAdjacentElement("afterend", container);
            } else if (footer && footer.parentNode === workspace) {
                workspace.insertBefore(container, footer);
            } else {
                workspace.appendChild(container);
            }
        }

        container.innerHTML = "";

        const grid = document.createElement("div");
        grid.className = "dealerp-gl-grid";

        if (habilitations.dashboard_logistique) {
            grid.appendChild(
                create_card("Vue d'ensemble", "chart-line", [
                    {
                        label: "Dashboard",
                        route: "gestion-logistique-dashboard",
                        icon: "bar-chart"
                    }
                ])
            );
        }

        grid.appendChild(
            create_card("Opérations", "truck", [
                {
                    label: "Dossiers",
                    route: "List/Dossier",
                    icon: "folder-open"
                },
                {
                    label: "Expéditions",
                    route: "List/Expedition",
                    icon: "truck"
                },
                {
                    label: "Prestations",
                    route: "List/Prestation",
                    icon: "briefcase"
                },
                {
                    label: "Tâches",
                    route: "List/Task",
                    icon: "check"
                },
                {
                    label: "Dépenses d'expédition",
                    route: "List/Expedition Expense",
                    icon: "wallet"
                }
            ])
        );

        if (habilitations.reporting_operationnel) {
            grid.appendChild(
                create_card("Pilotage", "chart-line", [
                    {
                        label: "Dossiers",
                        route: "List/Dossier",
                        icon: "folder-open"
                    },
                    {
                        label: "Expéditions",
                        route: "List/Expedition",
                        icon: "truck"
                    },
                    {
                        label: "Prestations",
                        route: "List/Prestation",
                        icon: "briefcase"
                    }
                ])
            );
        }

        grid.appendChild(
            create_card("Référentiels", "settings", [
                {
                    label: "Types de dossier",
                    route: "List/Type de dossier",
                    icon: "list"
                },
                {
                    label: "Types de prestation",
                    route: "List/Prestation Type",
                    icon: "list"
                },
                {
                    label: "Modèles de tâches",
                    route: "List/Prestation Type Task",
                    icon: "list"
                },
                {
                    label: "Types d'opération",
                    route: "List/Type operation",
                    icon: "list"
                },
                {
                    label: "Types de transit",
                    route: "List/Type de transit",
                    icon: "list"
                },
                {
                    label: "Modes de transport",
                    route: "List/Mode Transport",
                    icon: "truck"
                },
                {
                    label: "Ports",
                    route: "List/Port",
                    icon: "map-pin"
                }
            ])
        );

        container.appendChild(grid);
    }

    function init() {
        inject_css();

        frappe.call({
            method: "dealerp.api.dealerp_v1_habilitations.get_my_habilitations"
        }).then(r => {
            // La route peut avoir change pendant l'appel AJAX.
            if (!dealerp_is_logistique_route()) {
                return;
            }

            render(r.message || {
                dashboard_logistique: false,
                reporting_operationnel: false,
                reporting_financier: false
            });
        }).catch(() => {
            if (!dealerp_is_logistique_route()) {
                return;
            }

            render({
                dashboard_logistique: false,
                reporting_operationnel: false,
                reporting_financier: false
            });
        });
    }

    function dealerp_init_dashboard_when_ready() {
        if (!dealerp_is_logistique_route()) {
            dealerp_restore_workspace();
            return;
        }

        let attempts = 0;
        const max_attempts = 30;

        function wait_for_workspace() {
            if (!dealerp_is_logistique_route()) {
                dealerp_restore_workspace();
                return;
            }

            const workspace = document.querySelector(".layout-main-section");

            /*
             * Dès que la zone principale du Workspace existe,
             * le dashboard peut être initialisé.
             *
             * On ne dépend plus de .editor-js-container car
             * sa présence varie selon le rendu du Workspace Frappe.
             */
            if (workspace) {
                init();
                return;
            }

            attempts++;

            if (attempts < max_attempts) {
                setTimeout(wait_for_workspace, 100);
            }
        }

        setTimeout(wait_for_workspace, 100);
    }

    function dealerp_handle_route_change() {
        if (dealerp_is_logistique_route()) {
            dealerp_init_dashboard_when_ready();
        } else {
            /*
             * Dès qu'on quitte Gestion Logistique,
             * restauration immédiate du Workspace Frappe.
             */
            dealerp_restore_workspace();
        }
    }

    if (frappe.router && frappe.router.on) {
        frappe.router.on("change", dealerp_handle_route_change);
    }

    $(document).on("page-change", dealerp_handle_route_change);

    /*
     * Surveillance supplémentaire :
     * Frappe est une SPA et certains changements peuvent
     * reconstruire le DOM sans événement exploitable.
     */
    let dealerp_previous_route = null;

    setInterval(function () {
        const current_route = dealerp_is_logistique_route();

        if (current_route !== dealerp_previous_route) {
            dealerp_previous_route = current_route;
            dealerp_handle_route_change();
        }
    }, 300);

    setTimeout(dealerp_handle_route_change, 300);
})();


/*
 * ============================================================
 * DEALERP - GARDE-FOU DE NAVIGATION
 * ============================================================
 *
 * Frappe fonctionne comme une SPA :
 * les anciennes pages peuvent rester dans le DOM.
 *
 * Ce garde-fou nettoie systématiquement le dashboard DEALERP
 * dès que l'utilisateur quitte Gestion Logistique.
 *
 * IMPORTANT :
 * On ne vide jamais le Workspace des autres modules.
 * On supprime uniquement les éléments injectés par DEALERP.
 */

(function () {
    "use strict";

    function isGestionLogistique() {
        const path = (window.location.pathname || "")
            .replace(/\/+$/, "")
            .toLowerCase();

        return path === "/app/gestion-logistique";
    }

    function cleanupDealerpDashboard() {
        /*
         * Supprime UNIQUEMENT notre dashboard injecté.
         */
        document
            .querySelectorAll(".dealerp-gl-dashboard")
            .forEach(function (element) {
                element.remove();
            });

        /*
         * Restaure les éléments Workspace éventuellement masqués.
         */
        document
            .querySelectorAll(".editor-js-container")
            .forEach(function (element) {
                element.style.display = "";
            });

        document
            .querySelectorAll(".workspace-footer")
            .forEach(function (element) {
                element.style.display = "";
            });
    }

    function enforceCleanup() {
        /*
         * Si nous ne sommes PAS sur Gestion Logistique,
         * aucune trace du dashboard ne doit subsister.
         */
        if (!isGestionLogistique()) {
            cleanupDealerpDashboard();
        }
    }

    /*
     * Nettoyage avant et après stabilisation de la navigation SPA.
     */
    frappe.router.on("change", function () {
        enforceCleanup();

        setTimeout(enforceCleanup, 0);
        setTimeout(enforceCleanup, 100);
        setTimeout(enforceCleanup, 300);
    });

    /*
     * Protection au chargement initial.
     */
    $(document).ready(function () {
        enforceCleanup();
    });

    console.log(
        "[DEALERP] Garde-fou de navigation Gestion Logistique actif"
    );
})();
