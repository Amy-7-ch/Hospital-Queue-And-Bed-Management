/**
 * Admin Panel JavaScript - COMPLETE FILE
 */

const AdminApp = {
    currentSection: 'dashboard',
    departments: [],

    /**
     * Initialize admin panel
     */
    async init() {
        console.log('Initializing Admin Panel...');
        
        this.setupNavigation();
        this.setupSidebar();
        this.updateTime();
        setInterval(() => this.updateTime(), 1000);
        
        await this.loadDepartments();
        await this.loadDashboard();
        
        this.setupEventListeners();
        this.setupFormHandlers();
        
        console.log('Admin Panel initialized!');
    },

    /**
     * Setup sidebar navigation
     */
    setupNavigation() {
        const links = document.querySelectorAll('.sidebar-link');
        
        links.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const section = link.dataset.section;
                this.showSection(section);
                
                links.forEach(l => l.classList.remove('active'));
                link.classList.add('active');
            });
        });
    },

    /**
     * Setup sidebar toggle for mobile
     */
    setupSidebar() {
        const toggle = document.getElementById('sidebarToggle');
        const sidebar = document.getElementById('adminSidebar');
        
        if (toggle && sidebar) {
            toggle.addEventListener('click', () => {
                sidebar.classList.toggle('active');
            });
        }
    },

    /**
     * Show specific section
     */
    showSection(sectionId) {
        const sections = document.querySelectorAll('.admin-section');
        sections.forEach(s => s.classList.remove('active'));
        
        const target = document.getElementById(sectionId);
        if (target) {
            target.classList.add('active');
            this.currentSection = sectionId;
            this.loadSectionData(sectionId);
        }
    },

    /**
     * Load section-specific data
     */
    async loadSectionData(sectionId) {
        switch (sectionId) {
            case 'dashboard':
                await this.loadDashboard();
                break;
            case 'beds':
                await this.loadBedManagement();
                break;
            case 'queue':
                await this.loadQueueManagement();
                break;
            case 'appointments':
                await this.loadAppointmentManagement();
                break;
            case 'patients':
                await this.loadPatientManagement();
                break;
            case 'analytics':
                await this.loadAnalytics();
                break;
        }
    },

    /**
     * Update current time
     */
    updateTime() {
        const timeEl = document.getElementById('adminTime');
        if (timeEl) {
            timeEl.textContent = new Date().toLocaleString('en-IN', {
                weekday: 'short',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
        }
    },

    /**
     * Load departments
     */
    async loadDepartments() {
        try {
            const response = await API.queue.getDepartments();
            if (response.success) {
                this.departments = response.data;
                this.populateDepartmentFilters();
            }
        } catch (error) {
            console.error('Error loading departments:', error);
        }
    },

    /**
     * Populate department filter dropdowns
     */
    populateDepartmentFilters() {
        const filters = ['queueDeptFilter', 'appointmentDeptFilter'];
        
        filters.forEach(id => {
            const select = document.getElementById(id);
            if (select) {
                const firstOption = select.querySelector('option');
                select.innerHTML = '';
                if (firstOption) select.appendChild(firstOption);
                
                this.departments.forEach(dept => {
                    const option = document.createElement('option');
                    option.value = dept.id;
                    option.textContent = dept.name;
                    select.appendChild(option);
                });
            }
        });
    },

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Call next button
        const callNextBtn = document.getElementById('callNextBtn');
        if (callNextBtn) {
            callNextBtn.addEventListener('click', () => {
                const dept = document.getElementById('queueDeptFilter').value;
                if (dept) {
                    this.callPatient(dept);
                } else {
                    this.showToast('Please select a department first', 'warning');
                }
            });
        }

        // Patient search
        const patientSearch = document.getElementById('patientSearch');
        if (patientSearch) {
            patientSearch.addEventListener('input', Utils.debounce((e) => {
                this.searchPatients(e.target.value);
            }, 300));
        }

        // Bed filters
        const bedTypeFilter = document.getElementById('bedTypeFilter');
        const bedStatusFilter = document.getElementById('bedStatusFilter');
        
        if (bedTypeFilter) {
            bedTypeFilter.addEventListener('change', () => this.loadBedManagement());
        }
        if (bedStatusFilter) {
            bedStatusFilter.addEventListener('change', () => this.loadBedManagement());
        }
    },

    /**
     * Setup form handlers
     */
    setupFormHandlers() {
        // Bed action form
        const bedActionForm = document.getElementById('bedActionForm');
        if (bedActionForm) {
            bedActionForm.addEventListener('submit', (e) => this.handleBedAction(e));
        }

        // Add patient form
        const addPatientForm = document.getElementById('addPatientForm');
        if (addPatientForm) {
            addPatientForm.addEventListener('submit', (e) => this.handleAddPatient(e));
        }
    },

    /**
     * Handle bed action form submission
     */
    async handleBedAction(e) {
        e.preventDefault();
        
        const bedId = document.getElementById('bedActionId').value;
        const action = document.getElementById('bedActionType').value;
        const notes = document.getElementById('bedNotes').value;
        
        try {
            let response;
            
            switch (action) {
                case 'allocate':
                    const patientId = document.getElementById('bedPatientId').value;
                    const expectedDays = document.getElementById('expectedDays').value;
                    
                    if (!patientId) {
                        this.showToast('Please enter Patient ID', 'error');
                        return;
                    }
                    
                    response = await API.beds.allocate(bedId, {
                        patient_id: parseInt(patientId) || 1,
                        expected_days: parseInt(expectedDays) || 3,
                        notes: notes
                    });
                    break;
                    
                case 'release':
                    response = await API.beds.release(bedId, notes);
                    break;
                    
                case 'reserve':
                    response = await API.beds.reserve(bedId, notes);
                    break;
            }
            
            if (response && response.success) {
                this.showToast('Bed action completed successfully', 'success');
                this.closeBedModal();
                await this.loadBedManagement();
            }
        } catch (error) {
            this.showToast('Failed to perform bed action', 'error');
        }
    },

    /**
     * Handle add patient form submission
     */
    async handleAddPatient(e) {
        e.preventDefault();
        
        const name = document.getElementById('newPatientName').value.trim();
        const age = document.getElementById('newPatientAge').value;
        const gender = document.getElementById('newPatientGender').value;
        const phone = document.getElementById('newPatientPhone').value;
        const email = document.getElementById('newPatientEmail').value;
        const bloodGroup = document.getElementById('newPatientBlood').value;
        const address = document.getElementById('newPatientAddress').value;
        const emergency = document.getElementById('newPatientEmergency').value;
        
        if (!name) {
            this.showToast('Please enter patient name', 'error');
            return;
        }
        
        try {
            const response = await API.patients.register({
                name: name,
                age: age ? parseInt(age) : null,
                gender: gender,
                phone: phone,
                email: email,
                blood_group: bloodGroup,
                address: address,
                emergency_contact: emergency
            });
            
            if (response.success) {
                this.showToast(`Patient registered! ID: ${response.data.patient_id}`, 'success');
                this.closePatientModal();
                document.getElementById('addPatientForm').reset();
                await this.loadPatientManagement();
            }
        } catch (error) {
            this.showToast('Failed to register patient', 'error');
        }
    },

    /**
     * Search patients
     */
    async searchPatients(query) {
        const tbody = document.getElementById('patientsTableBody');
        if (!tbody) return;

        try {
            const response = await API.patients.getAll(query);
            
            if (response.success) {
                if (response.data.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="7" class="empty-message">No patients found</td></tr>';
                    return;
                }

                tbody.innerHTML = response.data.map(patient => `
                    <tr>
                        <td><strong>${patient.patient_id}</strong></td>
                        <td>${patient.name}</td>
                        <td>${patient.age || '--'}</td>
                        <td>${patient.gender ? Utils.capitalize(patient.gender) : '--'}</td>
                        <td>${patient.phone || '--'}</td>
                        <td>${patient.blood_group || '--'}</td>
                        <td>
                            <button class="action-btn view" onclick="AdminApp.viewPatient('${patient.patient_id}')">
                                <i class="fas fa-eye"></i>
                            </button>
                        </td>
                    </tr>
                `).join('');
            }
        } catch (error) {
            console.error('Error searching patients:', error);
        }
    },

    /**
     * Load dashboard data
     */
    async loadDashboard() {
        try {
            // Load bed summary
            const bedResponse = await API.beds.getSummary();
            if (bedResponse.success) {
                document.getElementById('dashTotalBeds').textContent = bedResponse.data.total;
                document.getElementById('dashAvailBeds').textContent = bedResponse.data.available;
                this.renderOccupancyChart(bedResponse.data.by_type);
            }

            // Load queue stats
            const queueResponse = await API.queue.getStatistics();
            if (queueResponse.success) {
                const totalWaiting = queueResponse.data.reduce((sum, s) => sum + s.total_waiting, 0);
                document.getElementById('dashQueueCount').textContent = totalWaiting;
                this.renderWaitTimeList(queueResponse.data);
            }

            // Load today's appointments
            const aptResponse = await API.appointments.getToday();
            if (aptResponse.success) {
                document.getElementById('dashAppointments').textContent = aptResponse.data.length;
            }

            // Load expected discharges
            const dischargeResponse = await API.beds.getDischargesToday();
            if (dischargeResponse.success) {
                this.renderDischargeList(dischargeResponse.data);
            }
        } catch (error) {
            console.error('Error loading dashboard:', error);
        }
    },

    /**
     * Render occupancy chart
     */
    renderOccupancyChart(data) {
        const container = document.getElementById('occupancyChart');
        if (!container) return;

        const colors = {
            general: '#10b981',
            icu: '#ef4444',
            emergency: '#f59e0b',
            pediatric: '#3b82f6',
            maternity: '#ec4899',
            surgical: '#8b5cf6'
        };

        container.innerHTML = data.map(bed => `
            <div class="occupancy-item">
                <span class="occupancy-label">${bed.ward_name}</span>
                <div class="occupancy-bar-container">
                    <div class="occupancy-bar-fill" style="width: ${bed.occupancy_rate}%; background: ${colors[bed.bed_type] || '#3b82f6'}"></div>
                </div>
                <span class="occupancy-value" style="color: ${colors[bed.bed_type] || '#3b82f6'}">${bed.occupancy_rate}%</span>
            </div>
        `).join('');
    },

    /**
     * Render wait time list
     */
    renderWaitTimeList(data) {
        const container = document.getElementById('waitTimeList');
        if (!container) return;

        container.innerHTML = data.map(dept => `
            <div class="wait-time-item">
                <span class="wait-time-dept">${dept.department_name}</span>
                <span class="wait-time-value">
                    <i class="fas fa-clock"></i>
                    ${Utils.formatDuration(dept.estimated_wait_time)}
                </span>
            </div>
        `).join('');
    },

    /**
     * Render discharge list
     */
    renderDischargeList(data) {
        const container = document.getElementById('dischargeList');
        if (!container) return;

        if (data.length === 0) {
            container.innerHTML = '<div class="empty-message">No discharges expected today</div>';
            return;
        }

        container.innerHTML = data.map(bed => `
            <div class="discharge-item">
                <h4>${bed.patient_name || 'Unknown Patient'}</h4>
                <p>Bed: ${bed.bed_number} | ${bed.ward_name}</p>
            </div>
        `).join('');
    },

    /**
     * Load bed management data
     */
    async loadBedManagement() {
        const tbody = document.getElementById('bedsTableBody');
        if (!tbody) return;

        const typeFilter = document.getElementById('bedTypeFilter')?.value || '';
        const statusFilter = document.getElementById('bedStatusFilter')?.value || '';

        try {
            tbody.innerHTML = '<tr><td colspan="8" class="loading">Loading...</td></tr>';
            
            let response;
            if (typeFilter) {
                response = await API.beds.getByType(typeFilter);
            } else {
                response = await API.beds.getAll();
            }
            
            if (response.success) {
                let beds = response.data;
                
                // Apply status filter
                if (statusFilter) {
                    beds = beds.filter(b => b.status === statusFilter);
                }
                
                if (beds.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="8" class="empty-message">No beds found</td></tr>';
                    return;
                }

                tbody.innerHTML = beds.map(bed => `
                    <tr>
                        <td><strong>${bed.bed_number}</strong></td>
                        <td>${bed.ward_name}</td>
                        <td>Floor ${bed.floor}</td>
                        <td><span class="status-badge ${bed.status}">${bed.status}</span></td>
                        <td>${bed.patient_name || '--'}</td>
                        <td>${bed.admission_date ? Utils.formatDate(bed.admission_date) : '--'}</td>
                        <td>${bed.expected_discharge ? Utils.formatDate(bed.expected_discharge) : '--'}</td>
                        <td>${this.getBedActionButtons(bed)}</td>
                    </tr>
                `).join('');
            }
        } catch (error) {
            console.error('Error loading beds:', error);
            tbody.innerHTML = '<tr><td colspan="8" class="empty-message">Error loading data</td></tr>';
        }
    },

    /**
     * Get bed action buttons based on status
     */
    getBedActionButtons(bed) {
        switch (bed.status) {
            case 'available':
                return `
                    <button class="action-btn allocate" onclick="AdminApp.showBedAction(${bed.id}, 'allocate')">
                        <i class="fas fa-user-plus"></i>
                    </button>
                    <button class="action-btn edit" onclick="AdminApp.showBedAction(${bed.id}, 'reserve')">
                        <i class="fas fa-bookmark"></i>
                    </button>
                    <button class="action-btn secondary" onclick="AdminApp.setMaintenance(${bed.id})">
                        <i class="fas fa-tools"></i>
                    </button>
                `;
            case 'occupied':
                return `
                    <button class="action-btn release" onclick="AdminApp.showBedAction(${bed.id}, 'release')">
                        <i class="fas fa-sign-out-alt"></i>
                    </button>
                `;
            case 'reserved':
                return `
                    <button class="action-btn allocate" onclick="AdminApp.showBedAction(${bed.id}, 'allocate')">
                        <i class="fas fa-user-plus"></i>
                    </button>
                    <button class="action-btn release" onclick="AdminApp.releaseBed(${bed.id})">
                        <i class="fas fa-times"></i>
                    </button>
                `;
            case 'maintenance':
                return `
                    <button class="action-btn allocate" onclick="AdminApp.releaseBed(${bed.id})">
                        <i class="fas fa-check"></i>
                    </button>
                `;
            default:
                return '--';
        }
    },

    /**
     * Show bed action modal
     */
    showBedAction(bedId, action) {
        document.getElementById('bedActionId').value = bedId;
        document.getElementById('bedActionType').value = action;
        document.getElementById('bedNotes').value = '';
        document.getElementById('bedPatientId').value = '';
        document.getElementById('expectedDays').value = '3';
        
        const title = document.getElementById('bedModalTitle');
        const patientGroup = document.getElementById('patientSelectGroup');
        const daysGroup = document.getElementById('expectedDaysGroup');
        
        switch (action) {
            case 'allocate':
                title.textContent = 'Allocate Bed to Patient';
                patientGroup.style.display = 'block';
                daysGroup.style.display = 'block';
                break;
            case 'release':
                title.textContent = 'Release Bed';
                patientGroup.style.display = 'none';
                daysGroup.style.display = 'none';
                break;
            case 'reserve':
                title.textContent = 'Reserve Bed';
                patientGroup.style.display = 'none';
                daysGroup.style.display = 'none';
                break;
        }
        
        document.getElementById('bedActionModal').classList.add('active');
    },

    /**
     * Set bed to maintenance
     */
    async setMaintenance(bedId) {
        if (!confirm('Set this bed to maintenance mode?')) return;
        
        try {
            const response = await API.beds.setMaintenance(bedId, 'Under maintenance');
            if (response.success) {
                this.showToast('Bed set to maintenance', 'success');
                await this.loadBedManagement();
            }
        } catch (error) {
            this.showToast('Failed to update bed status', 'error');
        }
    },

    /**
     * Release bed directly
     */
    async releaseBed(bedId) {
        if (!confirm('Are you sure you want to release this bed?')) return;
        
        try {
            const response = await API.beds.release(bedId);
            if (response.success) {
                this.showToast('Bed released successfully', 'success');
                await this.loadBedManagement();
            }
        } catch (error) {
            this.showToast('Failed to release bed', 'error');
        }
    },

    /**
     * Load queue management data
     */
    async loadQueueManagement() {
        try {
            const response = await API.queue.getAllQueues();
            
            if (response.success) {
                const allQueues = response.data;
                
                let waiting = [], called = [], inConsult = [], completed = [];
                
                Object.values(allQueues).forEach(queue => {
                    queue.forEach(entry => {
                        switch (entry.status) {
                            case 'waiting': waiting.push(entry); break;
                            case 'called': called.push(entry); break;
                            case 'in_consultation': inConsult.push(entry); break;
                            case 'completed': completed.push(entry); break;
                        }
                    });
                });

                this.renderQueuePanel('waitingQueue', waiting, 'waiting');
                this.renderQueuePanel('calledQueue', called, 'called');
                this.renderQueuePanel('consultationQueue', inConsult, 'in_consultation');
                this.renderQueuePanel('completedQueue', completed, 'completed');

                document.getElementById('waitingCount').textContent = waiting.length;
                document.getElementById('calledCount').textContent = called.length;
                document.getElementById('consultCount').textContent = inConsult.length;
                document.getElementById('completedCount').textContent = completed.length;
            }
        } catch (error) {
            console.error('Error loading queue:', error);
        }
    },

    /**
     * Render queue panel
     */
    renderQueuePanel(containerId, entries, status) {
        const container = document.getElementById(containerId);
        if (!container) return;

        if (entries.length === 0) {
            container.innerHTML = '<div class="empty-message">No patients</div>';
            return;
        }

        container.innerHTML = entries.map(entry => `
            <div class="queue-item ${entry.priority}">
                <div class="queue-item-info">
                    <div class="queue-token">${entry.token_number}</div>
                    <div>
                        <div class="queue-patient-name">${entry.patient_name}</div>
                        <div class="queue-patient-dept">${this.getDepartmentName(entry.department)}</div>
                    </div>
                </div>
                <div class="queue-item-actions">
                    ${this.getQueueActionButtons(entry)}
                </div>
            </div>
        `).join('');
    },

    /**
     * Get department name
     */
    getDepartmentName(deptId) {
        const dept = this.departments.find(d => d.id === deptId);
        return dept ? dept.name : deptId;
    },

    /**
     * Get queue action buttons
     */
    getQueueActionButtons(entry) {
        switch (entry.status) {
            case 'waiting':
                return `
                    <button class="queue-action-btn call" onclick="AdminApp.callPatient('${entry.department}')">Call</button>
                    <button class="queue-action-btn cancel" onclick="AdminApp.cancelQueueEntry(${entry.id})">Cancel</button>
                `;
            case 'called':
                return `<button class="queue-action-btn start" onclick="AdminApp.startConsultation(${entry.id})">Start</button>`;
            case 'in_consultation':
                return `<button class="queue-action-btn complete" onclick="AdminApp.completeConsultation(${entry.id})">Complete</button>`;
            default:
                return '';
        }
    },

    /**
     * Call next patient
     */
    async callPatient(department) {
        try {
            const response = await API.queue.callNext(department);
            if (response.success) {
                this.showToast(`Calling Token ${response.data.token_number}`, 'success');
                await this.loadQueueManagement();
            }
        } catch (error) {
            this.showToast('No patients waiting', 'warning');
        }
    },

    /**
     * Start consultation
     */
    async startConsultation(entryId) {
        try {
            const response = await API.queue.startConsultation(entryId);
            if (response.success) {
                this.showToast('Consultation started', 'success');
                await this.loadQueueManagement();
            }
        } catch (error) {
            this.showToast('Failed to start consultation', 'error');
        }
    },

    /**
     * Complete consultation
     */
    async completeConsultation(entryId) {
        try {
            const response = await API.queue.completeConsultation(entryId);
            if (response.success) {
                this.showToast('Consultation completed', 'success');
                await this.loadQueueManagement();
            }
        } catch (error) {
            this.showToast('Failed to complete consultation', 'error');
        }
    },

    /**
     * Cancel queue entry
     */
    async cancelQueueEntry(entryId) {
        if (!confirm('Cancel this queue entry?')) return;
        
        try {
            const response = await API.queue.cancelEntry(entryId, 'Cancelled by admin');
            if (response.success) {
                this.showToast('Queue entry cancelled', 'success');
                await this.loadQueueManagement();
            }
        } catch (error) {
            this.showToast('Failed to cancel entry', 'error');
        }
    },

    /**
     * Load appointment management
     */
    async loadAppointmentManagement() {
        const tbody = document.getElementById('appointmentsTableBody');
        if (!tbody) return;

        const dateFilter = document.getElementById('appointmentDateFilter');
        if (dateFilter && !dateFilter.value) {
            dateFilter.value = Utils.getTodayDate();
        }

        try {
            tbody.innerHTML = '<tr><td colspan="8" class="loading">Loading...</td></tr>';
            
            const response = await API.appointments.getToday();
            
            if (response.success) {
                if (response.data.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="8" class="empty-message">No appointments found</td></tr>';
                    return;
                }

                tbody.innerHTML = response.data.map(apt => `
                    <tr>
                        <td><strong>${apt.appointment_id}</strong></td>
                        <td>${apt.patient_name}</td>
                        <td>${apt.patient_phone || '--'}</td>
                        <td>${this.getDepartmentName(apt.department)}</td>
                        <td>${Utils.formatDate(apt.appointment_date || Utils.getTodayDate())}</td>
                        <td>${Utils.formatTime(apt.time_slot)}</td>
                        <td><span class="status-badge ${apt.status}">${apt.status}</span></td>
                        <td>
                            ${apt.status === 'scheduled' ? `
                                <button class="action-btn allocate" onclick="AdminApp.completeAppointment('${apt.appointment_id}')">
                                    <i class="fas fa-check"></i>
                                </button>
                                <button class="action-btn delete" onclick="AdminApp.cancelAppointment('${apt.appointment_id}')">
                                    <i class="fas fa-times"></i>
                                </button>
                            ` : '--'}
                        </td>
                    </tr>
                `).join('');
            }
        } catch (error) {
            console.error('Error loading appointments:', error);
            tbody.innerHTML = '<tr><td colspan="8" class="empty-message">Error loading data</td></tr>';
        }
    },

    /**
     * Complete appointment
     */
    async completeAppointment(appointmentId) {
        try {
            const response = await API.appointments.complete(appointmentId);
            if (response.success) {
                this.showToast('Appointment completed', 'success');
                await this.loadAppointmentManagement();
            }
        } catch (error) {
            this.showToast('Failed to complete appointment', 'error');
        }
    },

    /**
     * Cancel appointment
     */
    async cancelAppointment(appointmentId) {
        if (!confirm('Cancel this appointment?')) return;
        
        try {
            const response = await API.appointments.cancel(appointmentId);
            if (response.success) {
                this.showToast('Appointment cancelled', 'success');
                await this.loadAppointmentManagement();
            }
        } catch (error) {
            this.showToast('Failed to cancel appointment', 'error');
        }
    },

    /**
     * Load patient management
     */
    async loadPatientManagement() {
        const tbody = document.getElementById('patientsTableBody');
        if (!tbody) return;

        try {
            tbody.innerHTML = '<tr><td colspan="7" class="loading">Loading...</td></tr>';
            
            const response = await API.patients.getAll();
            
            if (response.success) {
                if (response.data.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="7" class="empty-message">No patients registered</td></tr>';
                    return;
                }

                tbody.innerHTML = response.data.map(patient => `
                    <tr>
                        <td><strong>${patient.patient_id}</strong></td>
                        <td>${patient.name}</td>
                        <td>${patient.age || '--'}</td>
                        <td>${patient.gender ? Utils.capitalize(patient.gender) : '--'}</td>
                        <td>${patient.phone || '--'}</td>
                        <td>${patient.blood_group || '--'}</td>
                        <td>
                            <button class="action-btn view" onclick="AdminApp.viewPatient('${patient.patient_id}')">
                                <i class="fas fa-eye"></i>
                            </button>
                        </td>
                    </tr>
                `).join('');
            }
        } catch (error) {
            console.error('Error loading patients:', error);
            tbody.innerHTML = '<tr><td colspan="7" class="empty-message">Error loading data</td></tr>';
        }
    },

    /**
     * View patient details
     */
    async viewPatient(patientId) {
        try {
            const response = await API.patients.getById(patientId);
            if (response.success) {
                const p = response.data;
                alert(`
Patient Details:
-----------------
ID: ${p.patient_id}
Name: ${p.name}
Age: ${p.age || 'N/A'}
Gender: ${p.gender || 'N/A'}
Phone: ${p.phone || 'N/A'}
Email: ${p.email || 'N/A'}
Blood Group: ${p.blood_group || 'N/A'}
Address: ${p.address || 'N/A'}
                `);
            }
        } catch (error) {
            this.showToast('Failed to load patient details', 'error');
        }
    },

    /**
     * Load analytics
     */
    async loadAnalytics() {
        try {
            // Load moving average stats
            const maResponse = await API.queue.getMovingAverageStats();
            if (maResponse.success) {
                this.renderMovingAverageStats(maResponse.data);
            }

            // Load peak hours
            const peakResponse = await API.queue.getPeakHours();
            if (peakResponse.success) {
                this.renderPeakHoursAnalysis(peakResponse.data);
            }

            // Load department performance
            const statsResponse = await API.queue.getStatistics();
            if (statsResponse.success) {
                this.renderDeptPerformance(statsResponse.data);
            }
        } catch (error) {
            console.error('Error loading analytics:', error);
        }
    },

    /**
     * Render moving average statistics
     */
    renderMovingAverageStats(data) {
        const container = document.getElementById('movingAvgStats');
        if (!container) return;

        container.innerHTML = `
            <div class="analytics-stat-row">
                <span class="analytics-stat-label">Algorithm</span>
                <span class="analytics-stat-value">Weighted Moving Average</span>
            </div>
            <div class="analytics-stat-row">
                <span class="analytics-stat-label">Window Size</span>
                <span class="analytics-stat-value">Last ${data.window_size} patients</span>
            </div>
            <hr style="margin: 15px 0; border: none; border-top: 1px solid #e2e8f0;">
            ${data.departments.map(dept => `
                <div class="analytics-stat-row">
                    <span class="analytics-stat-label">${this.getDepartmentName(dept.department)}</span>
                    <span class="analytics-stat-value">${dept.weighted_average.toFixed(1)} min avg</span>
                </div>
            `).join('')}
        `;
    },

    /**
     * Render peak hours analysis
     */
    renderPeakHoursAnalysis(data) {
        const container = document.getElementById('peakHoursAnalysis');
        if (!container) return;

        const peakHoursFormatted = data.peak_hours.length > 0 
            ? data.peak_hours.map(h => `${h}:00`).join(', ') 
            : 'No data yet';
            
        const recommendedFormatted = data.recommended_visit_hours.length > 0 
            ? data.recommended_visit_hours.slice(0, 4).map(h => `${h}:00`).join(', ') 
            : 'No data yet';

        container.innerHTML = `
            <div class="analytics-stat-row">
                <span class="analytics-stat-label">Peak Hours (Busiest)</span>
                <span class="analytics-stat-value" style="color: #ef4444;">${peakHoursFormatted}</span>
            </div>
            <div class="analytics-stat-row">
                <span class="analytics-stat-label">Recommended Visit Time</span>
                <span class="analytics-stat-value" style="color: #10b981;">${recommendedFormatted}</span>
            </div>
            <hr style="margin: 15px 0; border: none; border-top: 1px solid #e2e8f0;">
            <p style="font-size: 0.85rem; color: #64748b;">
                <i class="fas fa-info-circle"></i> 
                Peak hours are calculated based on historical patient check-in data. 
                Recommend patients to visit during off-peak hours for shorter wait times.
            </p>
        `;
    },

    /**
     * Render department performance
     */
    renderDeptPerformance(data) {
        const container = document.getElementById('deptPerformance');
        if (!container) return;

        container.innerHTML = `
            <table class="admin-table" style="margin: 0;">
                <thead>
                    <tr>
                        <th>Department</th>
                        <th>Waiting</th>
                        <th>In Consultation</th>
                        <th>Completed Today</th>
                        <th>Avg Wait Time</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.map(dept => `
                        <tr>
                            <td><strong>${dept.department_name}</strong></td>
                            <td>${dept.total_waiting}</td>
                            <td>${dept.total_in_consultation}</td>
                            <td>${dept.total_completed}</td>
                            <td>${Utils.formatDuration(dept.estimated_wait_time)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    },

    /**
     * Show toast notification
     */
    showToast(message, type = 'success') {
        const toast = document.getElementById('toast');
        const toastMessage = document.getElementById('toastMessage');
        
        if (toast && toastMessage) {
            toast.className = `toast ${type}`;
            toastMessage.textContent = message;
            toast.classList.add('show');
            
            setTimeout(() => {
                toast.classList.remove('show');
            }, 3000);
        } else {
            alert(message);
        }
    },

    /**
     * Close bed modal
     */
    closeBedModal() {
        document.getElementById('bedActionModal').classList.remove('active');
    },

    /**
     * Close patient modal
     */
    closePatientModal() {
        document.getElementById('addPatientModal').classList.remove('active');
    }
};

// Global functions for onclick handlers
function closeBedModal() {
    AdminApp.closeBedModal();
}

function closePatientModal() {
    AdminApp.closePatientModal();
}

function showAddPatientModal() {
    document.getElementById('addPatientModal').classList.add('active');
}

function loadBedManagement() {
    AdminApp.loadBedManagement();
}

function loadQueueManagement() {
    AdminApp.loadQueueManagement();
}

function loadAppointmentManagement() {
    AdminApp.loadAppointmentManagement();
}

function loadPatientManagement() {
    AdminApp.loadPatientManagement();
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    AdminApp.init();
});

// Expose to global scope
window.AdminApp = AdminApp;