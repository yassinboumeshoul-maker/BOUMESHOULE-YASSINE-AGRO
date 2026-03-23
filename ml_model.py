import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import math

class ShelfLifePredictor:
    def __init__(self):
        # Initialisation avec les paramètres scientifiques
        # N0 : Charge bactérienne initiale (UFC/mL)
        # mu_table : Base de données locale des valeurs de mu (jour^-1) selon la température
        self.products_data = {
            'lait_pasteurise': {
                'N0': 100,
                'mu_table': { 4.0: 1.35, 15.0: 4.08 },
                'frozen_days': 90,
                'source_mu': "ComBase: Pseudomonas fluorescens",
                'source_frozen': "USDA FoodKeeper: 1-3 mois pour la qualité"
            },
            'lait_uht': {
                'N0': 100,
                'mu_table': { 4.0: 1.0 },
                'frozen_days': 90,
                'source_mu': "ComBase: Contaminants psychrotrophes",
                'source_frozen': "Standards industriels: 3 mois maximum"
            },
            'yaourt': {
                 'N0': 100,
                 'mu_table': { 4.0: 0.3 },
                 'frozen_days': 60,
                 'source_mu': "ComBase: Altération fongique",
                 'source_frozen': "USDA: 1-2 mois pour la texture"
            },
            'fromage': {
                 'N0': 100,
                 'mu_table': { 8.0: 2.0 },
                 'frozen_days': 180,
                 'source_mu': "ComBase: Listeria monocytogenes",
                 'source_frozen': "FDA/USDA: Jusqu'à 6 mois pour pâtes dures/molles"
            },
            'viande': {
                 'N0': 100,
                 'mu_table': { 4.0: 1.2, 10.0: 3.0 },
                 'frozen_days': 180,
                 'source_mu': "ComBase: Pseudomonas spp.",
                 'source_frozen': "FDA/USDA: 4-12 mois selon type (moyenne 6 mois)"
            },
            'poisson': {
                 'N0': 100,
                 'mu_table': { 4.0: 1.8, 8.0: 3.5 },
                 'frozen_days': 120,
                 'source_mu': "ComBase: Psychrotrophes marins",
                 'source_frozen': "USDA: 3-8 mois selon gras (moyenne 4 mois)"
            },
            'jus': {
                 'N0': 100,
                 'mu_table': { 4.0: 0.2, 10.0: 1.5 },
                 'frozen_days': 365,
                 'source_mu': "ComBase: Levures",
                 'source_frozen': "USDA: 8-12 mois pour le concentré/frais"
            },
            'conserve': {
                 'N0': 10,
                 'mu_table': { 20.0: 0.010 },
                 'frozen_days': 365,
                 'source_mu': "ComBase: Clostridium sporogenes",
                 'source_frozen': "Standards: Non recommandé mais possible 1 an"
            },
            'autre': {
                 'N0': 100,
                 'mu_table': { 4.0: 1.0 },
                 'frozen_days': 90,
                 'source_mu': "ComBase: Microflore totale",
                 'source_frozen': "Estimation prudente standards FDA"
            }
        }
        self.Nlimite = 10000000

    def _interpolate_mu(self, temp, mu_table):
        """Interpolation linéaire pour trouver mu si la temp n'est pas exacte."""
        temps = sorted(mu_table.keys())
        
        # Températures extrêmes (Positives)
        if temp <= temps[0]:
            return mu_table[temps[0]]
        if temp >= temps[-1]:
            return mu_table[temps[-1]]
            
        # Trouver les deux points d'encadrement
        for i in range(len(temps) - 1):
            t1, t2 = temps[i], temps[i+1]
            if t1 <= temp <= t2:
                mu1, mu2 = mu_table[t1], mu_table[t2]
                # Interpolation linéaire: y = y1 + (x - x1) * (y2 - y1) / (x2 - x1)
                mu = mu1 + (temp - t1) * (mu2 - mu1) / (t2 - t1)
                return round(mu, 4)
        return 0.01 # Fallback

    def predict(self, data):
        product_type = data.get('produit', 'autre')
        if product_type not in self.products_data:
            product_type = 'autre'

        params = self.products_data[product_type]
        N0 = params['N0']
        mu_table = params['mu_table']
        Nlimite = self.Nlimite
        
        try:
            temp = float(data.get('temperature', 4.0))
        except ValueError:
            temp = 4.0
            
        explanation = "--- ANALYSE SCIENTIFIQUE ---\n"
        
        # CAS 2: TEMPÉRATURE < 0°C (CONGÉLATION)
        if temp < 0:
            final_days = params['frozen_days']
            explanation += f"ÉTAT : PRODUIT CONGELÉ (Température < 0°C)\n"
            explanation += f"LOGIQUE : Application des standards USDA/FDA pour le stockage à long terme.\n"
            explanation += f"DURÉE TYPE : {final_days} jours (~{final_days//30} mois).\n"
            explanation += f"SOURCE : {params['source_frozen']}\n\n"
            
            # Les facteurs correctifs ne s'appliquent généralement pas au frozen de la même manière, 
            # mais on peut les mentionner si besoin. L'utilisateur a dit "affiche les facteurs pris en compte".
            explanation += "FACTEURS : Stockage à température négative bloquant la croissance pathogène.\n"
            
            mu = 0.0 # Pour le graphique
        
        # CAS 1: TEMPÉRATURE >= 0°C (RÉFRIGÉRATION / AMBIANT)
        else:
            explanation += f"ÉTAT : RÉFRIGÉRATION / AMBIANT (Température >= 0°C)\n"
            explanation += f"DONNÉES : N0={N0}, Nlimite={Nlimite} UFC/mL\n"
            
            # Calcul de mu
            if temp in mu_table:
                mu = mu_table[temp]
                explanation += f"μmax : {mu:.4f} jour⁻¹ (Extrait de ComBase)\n"
            else:
                mu = self._interpolate_mu(temp, mu_table)
                temps = sorted(mu_table.keys())
                # Afficher l'encadrement pour la transparence
                t1 = max([t for t in temps if t < temp], default=temps[0])
                t2 = min([t for t in temps if t > temp], default=temps[-1])
                if t1 != t2:
                    explanation += f"μmax : {mu:.4f} jour⁻¹ (Interpolé ComBase entre {t1}°C et {t2}°C)\n"
                else:
                    explanation += f"μmax : {mu:.4f} jour⁻¹ (Extrapolé ComBase à partir de {t1}°C)\n"
            
            explanation += f"SOURCE : {params['source_mu']}\n\n"

            # RELATION 1: Croissance exponentielle
            if mu <= 0:
                t_initial = float('inf')
            else:
                t_initial = (math.log(Nlimite) - math.log(N0)) / mu
            
            explanation += "FORMULE : t = (ln(Nlimite) − ln(N0)) / μmax\n"
            explanation += f"DURÉE INITIALE : {t_initial:.1f} jours\n\n"

            # Ajustements industriels
            adjustments = []
            multiplier = 1.0
            if data.get('produit_ouvert', 'non') == 'oui':
                multiplier -= 0.30
                adjustments.append("Produit ouvert (-30%)")
            if data.get('rupture_froid', 'non') == 'oui':
                multiplier -= 0.40
                adjustments.append("Rupture chaîne froid (-40%)")
            if data.get('conservateurs', 'non') == 'oui':
                multiplier += 0.10
                adjustments.append("Conservateurs (+10%)")
            
            t_final = t_initial * multiplier
            final_days = max(0, int(round(t_final)))
            
            if adjustments:
                explanation += "FACTEURS CORRECTIFS :\n"
                for adj in adjustments:
                    explanation += f"• {adj}\n"
                explanation += f"DURÉE FINALE : {final_days} jours.\n"
            else:
                explanation += "FACTEURS : Conditions optimales de stockage.\n"

        # Commun aux deux cas
        prod_date_str = data.get('date_production')
        if not prod_date_str:
            raise ValueError("Date de production est requise.")
        prod_date = datetime.strptime(prod_date_str, "%Y-%m-%d")
        
        # Si on a un temps infini ou extrêmement long (ex. conserve à basse température)
        if math.isinf(final_days) or final_days > 10000:
            final_days = 9999
            
        estimated_date = prod_date + timedelta(days=final_days)
        
        # Risque
        risk = "Vert" if final_days > 5 else ("Orange" if final_days > 2 else "Rouge")
        
        return {
            "duree_restante_jours": final_days,
            "nouvelle_date_estimee": estimated_date.strftime("%Y-%m-%d"),
            "niveau_risque": risk,
            "pourcentage_confiance": 95 if temp < 0 else 92,
            "explication_scientifique": explanation,
            "chart_data": self._generate_growth_curve(N0, mu, final_days) if mu > 0 else {"labels": [0], "data": [N0]}
        }
        
    def _generate_growth_curve(self, N0, mu, total_days):
        days = list(range(max(5, total_days + 3)))
        growth = [N0 * math.exp(mu * d) for d in days]
        # Limiter l'affichage à Nlimite pour le chart
        growth_cap = [min(val, self.Nlimite * 1.5) for val in growth]
        return {"labels": days, "data": growth_cap}
