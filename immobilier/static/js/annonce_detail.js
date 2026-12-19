// Initialisation de la carte Leaflet
function initMap() {
    // Vérifie si les données et les coordonnées existent
    if (!window.annonceData || 
        !window.annonceData.latitude || 
        !window.annonceData.longitude) {
        console.warn('Données de carte manquantes');
        return;
    }

    const { latitude, longitude, titre } = window.annonceData;
    
    try {
        // Crée la carte
        const map = L.map('map').setView([latitude, longitude], 13);
        
        // Ajoute le fond de carte OpenStreetMap
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        }).addTo(map);

        // Ajoute le marqueur
        L.marker([latitude, longitude])
            .addTo(map)
            .bindPopup(titre)
            .openPopup();
    } catch (error) {
        console.error('Erreur lors de l\'initialisation de la carte:', error);
    }
}

// Attend que le DOM soit chargé
if (document.readyState !== 'loading') {
    initMap();
} else {
    document.addEventListener('DOMContentLoaded', initMap);
}