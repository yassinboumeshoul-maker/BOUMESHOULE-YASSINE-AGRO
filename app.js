document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('prediction-form');
    const resultsPanel = document.getElementById('results-panel');
    const submitBtn = document.getElementById('submit-btn');
    const btnText = submitBtn.querySelector('.btn-text');
    const spinner = submitBtn.querySelector('.spinner');
    
    // UI Elements for results
    const uiDuree = document.getElementById('res-duree');
    const uiDate = document.getElementById('res-date');
    const uiRisk = document.getElementById('res-risk');
    const uiExplication = document.getElementById('res-explication');
    


    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // Setup Loading State
        btnText.classList.add('hidden');
        spinner.classList.remove('hidden');
        submitBtn.disabled = true;

        // Gather form data
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());
        
        // Handle checkboxes explicitly since unchecked ones don't appear in FormData
        const checkboxes = ['produit_ouvert', 'rupture_froid', 'conservateurs'];
        checkboxes.forEach(cb => {
            data[cb] = form.elements[cb].checked ? 'oui' : 'non';
        });

        try {
            // Call Backend API
            const response = await fetch('http://localhost:5000/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            if (!response.ok) {
                throw new Error('Erreur de connexion au serveur ML');
            }

            const result = await response.json();
            
            // Update UI
            displayResults(result);
            
        } catch (error) {
            console.error(error);
            alert("Erreur lors de la prédiction : " + error.message + "\nAssurez-vous que le backend Flask est en cours d'exécution.");
        } finally {
            // Restore button state
            btnText.classList.remove('hidden');
            spinner.classList.add('hidden');
            submitBtn.disabled = false;
        }
    });

    function displayResults(data) {
        // Show panel
        resultsPanel.classList.remove('hidden');
        
        // Scroll to results on mobile
        if(window.innerWidth < 900) {
            resultsPanel.scrollIntoView({ behavior: 'smooth' });
        }

        uiDuree.textContent = `${data.duree_restante_jours} Jours`;
        uiDate.textContent = data.nouvelle_date_estimee;
        
        uiRisk.textContent = data.niveau_risque;
        uiRisk.className = `kpi-value risk-badge risk-${data.niveau_risque}`;
        
        uiExplication.innerText = data.explication_scientifique;


    }



    // Dynamic Form adjustments
    const productSelect = document.getElementById('produit');
    productSelect.addEventListener('change', (e) => {
        const product = e.target.value;
        const phInput = document.getElementById('ph');

        // Set realistic defaults based on product selection
        const defaults = {
            'lait_uht': { ph: 6.7 },
            'lait_pasteurise': { ph: 6.7 },
            'jus': { ph: 3.5 },
            'yaourt': { ph: 4.5 },
            'viande': { ph: 6.8 },
            'poisson': { ph: 6.7 },
            'fromage': { ph: 6.5 },
            'conserve': { ph: 6.0 },
            'autre': { ph: 7.0 }
        };

        if (defaults[product]) {
            phInput.value = defaults[product].ph;
            
            // Highlight fields briefly to show they updated automatically
            phInput.style.backgroundColor = 'rgba(79, 70, 229, 0.4)';
            
            setTimeout(() => {
                phInput.style.backgroundColor = '';
            }, 500);
        }
    });

    // Default dates
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('date_production').value = today;
    
    // Weather integration
    const btnMeteo = document.getElementById('btn-meteo');
    const villeInput = document.getElementById('ville');
    const meteoMsg = document.getElementById('meteo-msg');
    const tempInput = document.getElementById('temperature');
    const humInput = document.getElementById('humidite');
    const meteoSpinner = btnMeteo.querySelector('.meteo-spinner');
    const meteoBtnText = btnMeteo.querySelector('.btn-text');

    btnMeteo.addEventListener('click', async () => {
        const ville = villeInput.value.trim();
        if (!ville) {
            meteoMsg.textContent = "Veuillez saisir une ville.";
            meteoMsg.style.color = "#f87171";
            return;
        }

        // UI Loading
        meteoMsg.textContent = "";
        meteoBtnText.style.display = 'none';
        meteoSpinner.style.display = 'inline-block';
        btnMeteo.disabled = true;

        try {
            const response = await fetch('http://localhost:5000/weather', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ville })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Erreur réseau");
            }

            // Populate fields
            if (data.humidite !== undefined) humInput.value = data.humidite;

            // Show success
            meteoMsg.textContent = `Humidité récupérée pour ${data.ville} : ${data.humidite}%.`;
            meteoMsg.style.color = "#4ade80"; // green
            
            // Visual feedback
            humInput.style.backgroundColor = 'rgba(74, 222, 128, 0.4)';
            setTimeout(() => {
                humInput.style.backgroundColor = '';
            }, 1000);

        } catch (err) {
            meteoMsg.textContent = err.message;
            meteoMsg.style.color = "#f87171";
        } finally {
            meteoBtnText.style.display = 'inline-block';
            meteoSpinner.style.display = 'none';
            btnMeteo.disabled = false;
        }
    });

});
