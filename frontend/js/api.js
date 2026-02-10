/**
 * API Service for Hospital Management System
 */

const API_BASE_URL = 'http://localhost:5000/api';

const API = {
    /**
     * Generic fetch wrapper with error handling
     */
    async request(endpoint, options = {}) {
        try {
            const url = `${API_BASE_URL}${endpoint}`;
            const config = {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            };

            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'API request failed');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },

    /**
     * GET request
     */
    async get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    },

    /**
     * POST request
     */
    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },

    /**
     * PUT request
     */
    async put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    },

    /**
     * DELETE request
     */
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    },

    // =====================
    // BED API ENDPOINTS
    // =====================

    beds: {
        getAll() {
            return API.get('/beds/');
        },

        getByType(type) {
            return API.get(`/beds/?type=${type}`);
        },

        getSummary() {
            return API.get('/beds/summary');
        },

        getAvailable(type = '') {
            const query = type ? `?type=${type}` : '';
            return API.get(`/beds/available${query}`);
        },

        getDischargesToday() {
            return API.get('/beds/discharges-today');
        },

        getById(id) {
            return API.get(`/beds/${id}`);
        },

        allocate(bedId, data) {
            return API.post(`/beds/${bedId}/allocate`, data);
        },

        release(bedId, notes = '') {
            return API.post(`/beds/${bedId}/release`, { notes });
        },

        reserve(bedId, notes = '') {
            return API.post(`/beds/${bedId}/reserve`, { notes });
        },

        setMaintenance(bedId, notes = '') {
            return API.post(`/beds/${bedId}/maintenance`, { notes });
        }
    },

    // =====================
    // QUEUE API ENDPOINTS
    // =====================

    queue: {
        getDepartments() {
            return API.get('/queue/departments');
        },

        addToQueue(data) {
            return API.post('/queue/add', data);
        },

        getDepartmentQueue(department) {
            return API.get(`/queue/${department}`);
        },

        getAllQueues() {
            return API.get('/queue/all');
        },

        getEntry(entryId) {
            return API.get(`/queue/entry/${entryId}`);
        },

        callNext(department) {
            return API.post(`/queue/${department}/call-next`, {});
        },

        startConsultation(entryId) {
            return API.post(`/queue/entry/${entryId}/start`, {});
        },

        completeConsultation(entryId, notes = '') {
            return API.post(`/queue/entry/${entryId}/complete`, { notes });
        },

        cancelEntry(entryId, reason = '') {
            return API.post(`/queue/entry/${entryId}/cancel`, { reason });
        },

        getStatistics(department = '') {
            const query = department ? `?department=${department}` : '';
            return API.get(`/queue/statistics${query}`);
        },

        getWaitTime(department) {
            return API.get(`/queue/wait-time/${department}`);
        },

        getAllWaitTimes() {
            return API.get('/queue/wait-time/all');
        },

        getPatientWaitTime(entryId) {
            return API.get(`/queue/wait-time/patient/${entryId}`);
        },

        getMovingAverageStats() {
            return API.get('/queue/moving-average-stats');
        },

        getPeakHours(department = '') {
            const query = department ? `?department=${department}` : '';
            return API.get(`/queue/peak-hours${query}`);
        }
    },

    // =====================
    // APPOINTMENT API ENDPOINTS
    // =====================

    appointments: {
        getAvailableSlots(department, date) {
            return API.get(`/appointments/slots/${department}/${date}`);
        },

        book(data) {
            return API.post('/appointments/book', data);
        },

        getAll(filters = {}) {
            const params = new URLSearchParams(filters).toString();
            const query = params ? `?${params}` : '';
            return API.get(`/appointments/${query}`);
        },

        getToday() {
            return API.get('/appointments/today');
        },

        getById(appointmentId) {
            return API.get(`/appointments/${appointmentId}`);
        },

        cancel(appointmentId, reason = '') {
            return API.post(`/appointments/${appointmentId}/cancel`, { reason });
        },

        complete(appointmentId) {
            return API.post(`/appointments/${appointmentId}/complete`, {});
        },

        reschedule(appointmentId, newDate, newTimeSlot) {
            return API.post(`/appointments/${appointmentId}/reschedule`, {
                new_date: newDate,
                new_time_slot: newTimeSlot
            });
        }
    },

    // =====================
    // PATIENT API ENDPOINTS
    // =====================

    patients: {
        getAll(search = '') {
            const query = search ? `?search=${encodeURIComponent(search)}` : '';
            return API.get(`/patients/${query}`);
        },

        getById(patientId) {
            return API.get(`/patients/${patientId}`);
        },

        register(data) {
            return API.post('/patients/register', data);
        },

        update(patientId, data) {
            return API.put(`/patients/${patientId}`, data);
        },

        getHistory(patientId) {
            return API.get(`/patients/${patientId}/history`);
        }
    },

    // =====================
    // DASHBOARD API ENDPOINTS
    // =====================

    dashboard: {
        getData() {
            return API.get('/dashboard-data');
        },

        getHealth() {
            return API.get('/health');
        },

        getInfo() {
            return API.get('/info');
        }
    }
};

// Export for use in other modules
window.API = API;