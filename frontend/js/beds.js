/**
 * Bed Management Module
 */

const BedManager = {
    bedData: null,
    bedSummary: null,

    /**
     * Initialize bed display
     */
    async init() {
        await this.loadBedSummary();
    },

    /**
     * Load bed summary data
     */
    async loadBedSummary() {
        try {
            Utils.showLoading('bedSummaryGrid');
            const response = await API.beds.getSummary();
            
            if (response.success) {
                this.bedSummary = response.data;
                this.renderBedSummary();
                this.updateHeroStats();
            }
        } catch (error) {
            console.error('Error loading bed summary:', error);
            Utils.showError('bedSummaryGrid', 'Failed to load bed data');
        }
    },

    /**
     * Render bed summary cards
     */
    renderBedSummary() {
        const container = document.getElementById('bedSummaryGrid');
        if (!container || !this.bedSummary) return;

        const bedIcons = {
            general: 'fa-bed',
            icu: 'fa-heartbeat',
            emergency: 'fa-ambulance',
            pediatric: 'fa-baby',
            maternity: 'fa-female',
            surgical: 'fa-procedures'
        };

        container.innerHTML = this.bedSummary.by_type.map(bed => `
            <div class="bed-card">
                <div class="bed-card-header">
                    <h3>${bed.ward_name}</h3>
                    <div class="bed-icon ${bed.bed_type}">
                        <i class="fas ${bedIcons[bed.bed_type] || 'fa-bed'}"></i>
                    </div>
                </div>
                <div class="bed-stats">
                    <div class="bed-stat">
                        <div class="bed-stat-value available">${bed.available}</div>
                        <div class="bed-stat-label">Available</div>
                    </div>
                    <div class="bed-stat">
                        <div class="bed-stat-value occupied">${bed.occupied}</div>
                        <div class="bed-stat-label">Occupied</div>
                    </div>
                    <div class="bed-stat">
                        <div class="bed-stat-value">${bed.reserved}</div>
                        <div class="bed-stat-label">Reserved</div>
                    </div>
                    <div class="bed-stat">
                        <div class="bed-stat-value">${bed.total}</div>
                        <div class="bed-stat-label">Total</div>
                    </div>
                </div>
                <div class="occupancy-bar">
                    <div class="occupancy-fill" style="width: ${bed.occupancy_rate}%; background: ${Utils.getOccupancyColor(bed.occupancy_rate)}"></div>
                </div>
                <div class="occupancy-text">${bed.occupancy_rate}% Occupancy</div>
            </div>
        `).join('');
    },

    /**
     * Update hero section stats
     */
    updateHeroStats() {
        if (!this.bedSummary) return;

        document.getElementById('totalBeds').textContent = this.bedSummary.total;
        document.getElementById('availableBeds').textContent = this.bedSummary.available;
    },

    /**
     * Refresh bed data
     */
    async refresh() {
        await this.loadBedSummary();
    }
};

// Expose to global scope
window.BedManager = BedManager;

// Refresh function for button
function refreshBedData() {
    BedManager.refresh();
}