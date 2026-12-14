import frappe
from frappe.model.document import Document
from frappe.utils import flt


class PrestationLigne(Document):
    def validate(self):
        self.validate_prestation()
        self.validate_expedition()
        self.validate_quantite()
        self.calculate_previsionnel()

    def validate_prestation(self):
        if not self.prestation:
            frappe.throw("La ligne doit obligatoirement être rattachée à une Prestation.")

        if not frappe.db.exists("Prestation", self.prestation):
            frappe.throw("La Prestation sélectionnée n'existe pas.")

    def validate_expedition(self):
        if not self.expedition:
            return

        prestation_dossier = frappe.db.get_value(
            "Prestation",
            self.prestation,
            "dossier"
        )

        expedition_dossier = frappe.db.get_value(
            "Expedition",
            self.expedition,
            "deal_dossier"
        )

        if not expedition_dossier:
            frappe.throw(
                "L'expédition sélectionnée n'est rattachée à aucun Dossier."
            )

        if prestation_dossier != expedition_dossier:
            frappe.throw(
                "L'expédition sélectionnée n'appartient pas au Dossier de la Prestation."
            )

    def validate_quantite(self):
        if flt(self.qty) <= 0:
            frappe.throw("La quantité doit être supérieure à zéro.")

    def calculate_previsionnel(self):
        self.cout_prevu = flt(self.qty) * flt(self.cout_unitaire_prevu)
        self.vente_prevue = flt(self.qty) * flt(self.vente_unitaire_prevue)
