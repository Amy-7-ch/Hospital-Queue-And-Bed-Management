/**
 * Queue Management Module
 */

const QueueManager = {
    departments: [],
    queueData: {},
    statistics: [],

    /**
     * Initialize queue module
     */
    async init() {
        await this.loadDepartments();
        await this.loadQueueData();
        this.setupEventListeners();
    },

    /**
     * Load departments list
     */
    async loadDepartments() {
        try {
            const response = await API.queue.getDepartments();
            if (response.success) {
                this.departments = response.data;
                this.populateDepartmentDropdowns();
            }
        } catch (error) {
            console.error('Error loading departments:', error);
        }
    },

    /**
     * Populate department dropdowns
     */
    populateDepartmentDropdowns() {
        const dropdowns = ['department', 'aptDepartment'];
        
        dropdowns.forEach(id => {
            const dropdown = document.getElementById(id);
            if (dropdown) {
                dropdown.innerHTML = '<option value="">Select Department</option>';
                this.departments.forEach(dept => {
                    dropdown.innerHTML += `<option value="${dept.id}">${dept.name}</option>`;
                });
            }
        });
    },

    /**
     * Load queue data
     */
    async loadQueueData() {
        try {
            Utils.showLoading('queueDisplayGrid');
            const response = await API.queue.getStatistics();
            
            if (response.success) {
                this.statistics = response.data;
                this.renderQueueDisplay();
                this.updateHeroStats();
            }
        } catch (error) {
            console.error('Error loading queue data:', error);
            Utils.showError('queueDisplayGrid', 'Failed to load queue data');
        }
    },

    /**
     * Render queue display
     */
    renderQueueDisplay() {
        const container = document.getElementById('queueDisplayGrid');
        if (!container || !this.statistics) return;

        if (this.statistics.length === 0) {
            Utils.showEmpty('queueDisplayGrid', 'No departments available');
            return;
        }

        container.innerHTML = this.statistics.map(stat => `
            <div class="queue-card">
                <div class="queue-card-header">
                    <h3>${stat.department_name}</h3>
                    <span class="queue-count">${stat.total_waiting} waiting</span>
                </div>
                <div class="queue-info">
                    <div class="queue-info-item">
                        <div class="queue-info-value">${stat.current_token || '--'}</div>
                        <div class="queue-info-label">Current Token</div>
                    </div>
                    <div class="queue-info-item">
                        <div class="queue-info-value">${stat.last_called_token || '--'}</div>
                        <div class="queue-info-label">Now Serving</div>
                    </div>
                    <div class="queue-info-item">
                        <div class="queue-info-value">${stat.total_completed}</div>
                        <div class="queue-info-label">Completed</div>
                    </div>
                </div>
                <div class="wait-time-badge">
                    <i class="fas fa-clock"></i>
                    Est. Wait: ${Utils.formatDuration(stat.estimated_wait_time)}
                </div>
            </div>
        `).join('');
    },

    /**
     * Update hero stats
     */
    updateHeroStats() {
        if (!this.statistics) return;

        const totalWaiting = this.statistics.reduce((sum, s) => sum + s.total_waiting, 0);
        const avgWait = Math.round(
            this.statistics.reduce((sum, s) => sum + s.estimated_wait_time, 0) / 
            (this.statistics.length || 1)
        );

        document.getElementById('totalWaiting').textContent = totalWaiting;
        document.getElementById('avgWaitTime').textContent = `${avgWait} min`;
    },

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        const queueForm = document.getElementById('queueForm');
        if (queueForm) {
            queueForm.addEventListener('submit', (e) => this.handleQueueSubmit(e));
        }
    },

    /**
     * Handle queue form submission
     */
    async handleQueueSubmit(e) {
        e.preventDefault();

        const patientName = document.getElementById('patientName').value.trim();
        const department = document.getElementById('department').value;
        const priority = document.getElementById('priority').value;

        if (!patientName || !department) {
            Utils.showToast('Please fill in all required fields', 'error');
            return;
        }

        try {
            const response = await API.queue.addToQueue({
                patient_name: patientName,
                department: department,
                priority: priority
            });

            if (response.success) {
                this.showTokenModal(response.data);
                document.getElementById('queueForm').reset();
                await this.loadQueueData();
            }
        } catch (error) {
            console.error('Error adding to queue:', error);
            Utils.showToast('Failed to add to queue', 'error');
        }
    },

    /**
     * Show token modal
     */
    showTokenModal(data) {
        document.getElementById('displayToken').textContent = data.token_number;
        document.getElementById('displayDepartment').textContent = 
            this.departments.find(d => d.id === data.department)?.name || data.department;
        document.getElementById('displayWaitTime').textContent = 
            Utils.formatDuration(data.estimated_wait_time);
        document.getElementById('displayPosition').textContent = 
            `#${data.position_in_queue} in queue`;

        document.getElementById('tokenModal').classList.add('active');
    },

    /**
     * Refresh queue data
     */
    async refresh() {
        await this.loadQueueData();
    }
};

// Expose to global scope
window.QueueManager = QueueManager;

// Functions for buttons
function refreshQueueData() {
    QueueManager.refresh();
}

function closeTokenModal() {
    document.getElementById('tokenModal').classList.remove('active');
}

function printToken() {
    const tokenContent = document.querySelector('.token-display');
    if (tokenContent) {
        Utils.printElement('tokenModal');
    }
}