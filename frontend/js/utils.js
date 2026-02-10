/**
 * Utility Functions for Hospital Management System
 */

const Utils = {
    /**
     * Format date to readable string
     */
    formatDate(dateString) {
        if (!dateString) return '--';
        const date = new Date(dateString);
        return date.toLocaleDateString('en-IN', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    },

    /**
     * Format time to readable string
     */
    formatTime(timeString) {
        if (!timeString) return '--';
        const [hours, minutes] = timeString.split(':');
        const hour = parseInt(hours);
        const ampm = hour >= 12 ? 'PM' : 'AM';
        const hour12 = hour % 12 || 12;
        return `${hour12}:${minutes} ${ampm}`;
    },

    /**
     * Format datetime to readable string
     */
    formatDateTime(dateTimeString) {
        if (!dateTimeString) return '--';
        const date = new Date(dateTimeString);
        return date.toLocaleString('en-IN', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },

    /**
     * Format minutes to readable duration
     */
    formatDuration(minutes) {
        if (!minutes || minutes < 1) return 'Less than a minute';
        if (minutes < 60) return `${minutes} min`;
        const hours = Math.floor(minutes / 60);
        const mins = minutes % 60;
        if (mins === 0) return `${hours} hr`;
        return `${hours} hr ${mins} min`;
    },

    /**
     * Get status badge HTML
     */
    getStatusBadge(status) {
        const statusClasses = {
            'available': 'success',
            'occupied': 'danger',
            'reserved': 'warning',
            'maintenance': 'secondary',
            'waiting': 'info',
            'called': 'warning',
            'in_consultation': 'success',
            'completed': 'success',
            'cancelled': 'danger',
            'scheduled': 'info'
        };
        const className = statusClasses[status] || 'secondary';
        const displayText = status.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
        return `<span class="badge ${className}">${displayText}</span>`;
    },

    /**
     * Get occupancy color based on percentage
     */
    getOccupancyColor(rate) {
        if (rate < 50) return '#10b981';
        if (rate < 75) return '#f59e0b';
        return '#ef4444';
    },

    /**
     * Show loading state
     */
    showLoading(elementId) {
        const element = document.getElementById(elementId);
        if (element) {
            element.innerHTML = `
                <div class="loading">
                    <i class="fas fa-spinner fa-spin"></i> Loading...
                </div>
            `;
        }
    },

    /**
     * Show error state
     */
    showError(elementId, message) {
        const element = document.getElementById(elementId);
        if (element) {
            element.innerHTML = `
                <div class="empty-message" style="color: #ef4444;">
                    <i class="fas fa-exclamation-triangle"></i> ${message}
                </div>
            `;
        }
    },

    /**
     * Show empty state
     */
    showEmpty(elementId, message = 'No data available') {
        const element = document.getElementById(elementId);
        if (element) {
            element.innerHTML = `
                <div class="empty-message">
                    <i class="fas fa-inbox"></i> ${message}
                </div>
            `;
        }
    },

    /**
     * Show toast notification
     */
    showToast(message, type = 'success') {
        const toast = document.getElementById('toast');
        if (toast) {
            toast.className = `toast ${type}`;
            document.getElementById('toastMessage').textContent = message;
            toast.classList.add('show');
            
            setTimeout(() => {
                toast.classList.remove('show');
            }, 3000);
        } else {
            alert(message);
        }
    },

    /**
     * Debounce function
     */
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    /**
     * Get today's date in YYYY-MM-DD format
     */
    getTodayDate() {
        return new Date().toISOString().split('T')[0];
    },

    /**
     * Get minimum date for appointments (today)
     */
    getMinDate() {
        return this.getTodayDate();
    },

    /**
     * Get maximum date for appointments (30 days from now)
     */
    getMaxDate() {
        const date = new Date();
        date.setDate(date.getDate() + 30);
        return date.toISOString().split('T')[0];
    },

    /**
     * Validate phone number
     */
    validatePhone(phone) {
        const phoneRegex = /^[6-9]\d{9}$/;
        return phoneRegex.test(phone);
    },

    /**
     * Validate email
     */
    validateEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    },

    /**
     * Generate random color
     */
    getRandomColor() {
        const colors = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4'];
        return colors[Math.floor(Math.random() * colors.length)];
    },

    /**
     * Capitalize first letter
     */
    capitalize(str) {
        if (!str) return '';
        return str.charAt(0).toUpperCase() + str.slice(1);
    },

    /**
     * Truncate text
     */
    truncate(str, length = 50) {
        if (!str || str.length <= length) return str;
        return str.substring(0, length) + '...';
    },

    /**
     * Deep clone object
     */
    deepClone(obj) {
        return JSON.parse(JSON.stringify(obj));
    },

    /**
     * Check if object is empty
     */
    isEmpty(obj) {
        return Object.keys(obj).length === 0;
    },

    /**
     * Get current time formatted
     */
    getCurrentTime() {
        return new Date().toLocaleTimeString('en-IN', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
    },

    /**
     * Print element content
     */
    printElement(elementId) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const printWindow = window.open('', '_blank');
        printWindow.document.write(`
            <html>
            <head>
                <title>Print</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 20px; }
                    .token-number { font-size: 48px; font-weight: bold; text-align: center; }
                </style>
            </head>
            <body>
                ${element.innerHTML}
            </body>
            </html>
        `);
        printWindow.document.close();
        printWindow.print();
    }
};

// Export for use in other modules
window.Utils = Utils;