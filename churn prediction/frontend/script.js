document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('predictionForm');
    const resultsArea = document.getElementById('results');
    const submitBtn = document.getElementById('submitBtn');
    const probValue = document.getElementById('probValue');
    const meterBar = document.querySelector('.meter-bar');
    const statusIndicator = document.getElementById('statusIndicator');
    const statusText = document.getElementById('statusText');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // UI State
        submitBtn.classList.add('loading');
        submitBtn.disabled = true;
        resultsArea.classList.add('hidden');

        // Collect Form Data
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        // Process data to match backend schema
        const payload = {
            Gender: data.Gender,
            Senior_Citizen: data.Senior_Citizen,
            Partner: data.Partner,
            Dependents: data.Dependents,
            Tenure_Months: parseInt(data.Tenure_Months),
            Phone_Service: data.Phone_Service,
            Multiple_Lines: data.Multiple_Lines,
            Internet_Service: data.Internet_Service,
            Online_Security: data.Online_Security,
            Online_Backup: data.Online_Backup,
            Device_Protection: data.Device_Protection,
            Tech_Support: data.Tech_Support,
            Streaming_TV: data.Streaming_TV,
            Streaming_Movies: data.Streaming_Movies,
            Contract: data.Contract,
            Paperless_Billing: data.Paperless_Billing,
            Payment_Method: data.Payment_Method,
            Monthly_Charges: parseFloat(data.Monthly_Charges),
            Total_Charges: parseFloat(data.Monthly_Charges) * parseInt(data.Tenure_Months) // Simplified fallback
        };

        try {
            const response = await fetch('http://localhost:8000/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                throw new Error('Prediction failed');
            }

            const result = await response.json();

            // Update UI with results
            displayResults(result);

        } catch (error) {
            console.error('Error:', error);
            alert('Could not connect to the analysis engine. Please ensure the backend is running.');
        } finally {
            submitBtn.classList.remove('loading');
            submitBtn.disabled = false;
        }
    });

    function displayResults(result) {
        const prob = (result.churn_probability * 100).toFixed(1);
        
        // Show area
        resultsArea.classList.remove('hidden');
        resultsArea.style.opacity = '1';

        // Animate Probability
        let currentProb = 0;
        const interval = setInterval(() => {
            if (currentProb >= prob) {
                clearInterval(interval);
                probValue.textContent = `${prob}%`;
            } else {
                currentProb += 1;
                probValue.textContent = `${currentProb}%`;
            }
        }, 10);

        // Update Meter Bar
        meterBar.style.width = `${prob}%`;

        // Update Status Box
        if (result.prediction === 1) {
            statusIndicator.className = 'status-box status-high';
            statusText.textContent = 'HIGH RETENTION RISK';
        } else {
            statusIndicator.className = 'status-box status-low';
            statusText.textContent = 'LOW RETENTION RISK';
        }
    }
});
