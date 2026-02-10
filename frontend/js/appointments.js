/**
 * Appointment Management Module
 */

const AppointmentManager = {
    availableSlots: [],

    /**
     * Initialize appointments module
     */
    async init() {
        this.setupDateInput();
        this.setupEventListeners();
        await this.loadTodayAppointments();
    },

    /**
     * Setup date input constraints
     */
    setupDateInput() {
        const dateInput = document.getElementById('aptDate');
        if (dateInput) {
            dateInput.min = Utils.getMinDate();
            dateInput.max = Utils.getMaxDate();
        }
    },

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Date and department change handlers
        const dateInput = document.getElementById('aptDate');
        const deptInput = document.getElementById('aptDepartment');
        const appointmentForm = document.getElementById('appointmentForm');

        if (dateInput) {
            dateInput.addEventListener('change', () => this.loadAvailableSlots());
        }

        if (deptInput) {
            deptInput.addEventListener('change', () => this.loadAvailableSlots());
        }

        if (appointmentForm) {
            appointmentForm.addEventListener('submit', (e) => this.handleAppointmentSubmit(e));
        }
    },

    /**
     * Load available time slots
     */
    async loadAvailableSlots() {
        const department = document.getElementById('aptDepartment').value;
        const date = document.getElementById('aptDate').value;
        const timeSlotSelect = document.getElementById('aptTimeSlot');

        if (!department || !date) {
            timeSlotSelect.innerHTML = '<option value="">Select department and date first</option>';
            return;
        }

        try {
            timeSlotSelect.innerHTML = '<option value="">Loading...</option>';
            
            const response = await API.appointments.getAvailableSlots(department, date);
            
            if (response.success) {
                this.availableSlots = response.data.available_slots;
                
                if (this.availableSlots.length === 0) {
                    timeSlotSelect.innerHTML = '<option value="">No slots available</option>';
                } else {
                    timeSlotSelect.innerHTML = '<option value="">Select Time Slot</option>';
                    this.availableSlots.forEach(slot => {
                        timeSlotSelect.innerHTML += `<option value="${slot}">${Utils.formatTime(slot)}</option>`;
                    });
                }
            }
        } catch (error) {
            console.error('Error loading slots:', error);
            timeSlotSelect.innerHTML = '<option value="">Error loading slots</option>';
        }
    },

    /**
     * Handle appointment form submission
     */
    async handleAppointmentSubmit(e) {
        e.preventDefault();

        const patientName = document.getElementById('aptPatientName').value.trim();
        const phone = document.getElementById('aptPhone').value.trim();
        const department = document.getElementById('aptDepartment').value;
        const date = document.getElementById('aptDate').value;
        const timeSlot = document.getElementById('aptTimeSlot').value;
        const reason = document.getElementById('aptReason').value.trim();

        if (!patientName || !phone || !department || !date || !timeSlot) {
            Utils.showToast('Please fill in all required fields', 'error');
            return;
        }

        try {
            const response = await API.appointments.book({
                patient_name: patientName,
                patient_phone: phone,
                department: department,
                appointment_date: date,
                time_slot: timeSlot,
                reason: reason
            });

            if (response.success) {
                this.showConfirmationModal(response.data);
                document.getElementById('appointmentForm').reset();
                document.getElementById('aptTimeSlot').innerHTML = '<option value="">Select date first</option>';
                await this.loadTodayAppointments();
            }
        } catch (error) {
            console.error('Error booking appointment:', error);
            Utils.showToast(error.message || 'Failed to book appointment', 'error');
        }
    },

    /**
     * Show confirmation modal
     */
    showConfirmationModal(data) {
        document.getElementById('confirmAptId').textContent = data.appointment_id;
        document.getElementById('confirmPatient').textContent = data.patient_name;
        document.getElementById('confirmDept').textContent = 
            QueueManager.departments.find(d => d.id === data.department)?.name || data.department;
        document.getElementById('confirmDate').textContent = Utils.formatDate(data.date);
        document.getElementById('confirmTime').textContent = Utils.formatTime(data.time_slot);

        document.getElementById('appointmentModal').classList.add('active');
    },

    /**
     * Load today's appointments
     */
    async loadTodayAppointments() {
        const container = document.getElementById('todayAppointments');
        if (!container) return;

        try {
            Utils.showLoading('todayAppointments');
            const response = await API.appointments.getToday();

            if (response.success) {
                if (response.data.length === 0) {
                    Utils.showEmpty('todayAppointments', 'No appointments scheduled for today');
                } else {
                    container.innerHTML = response.data.map(apt => `
                        <div class="appointment-item">
                            <div class="appointment-info">
                                <h4>${apt.patient_name}</h4>
                                <p>${QueueManager.departments.find(d => d.id === apt.department)?.name || apt.department}</p>
                            </div>
                            <div class="appointment-time">
                                <span class="time">${Utils.formatTime(apt.time_slot)}</span>
                                <span class="status ${apt.status}">${Utils.capitalize(apt.status)}</span>
                            </div>
                        </div>
                    `).join('');
                }
            }
        } catch (error) {
            console.error('Error loading appointments:', error);
            Utils.showError('todayAppointments', 'Failed to load appointments');
        }
    }
};

// Expose to global scope
window.AppointmentManager = AppointmentManager;

// Close modal function
function closeAppointmentModal() {
    document.getElementById('appointmentModal').classList.remove('active');
}