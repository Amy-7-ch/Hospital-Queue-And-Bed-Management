/**
 * Main Application Entry Point
 */

const App = {
    /**
     * Initialize the application
     */
    async init() {
        console.log('Initializing Hospital Management System...');
        
        // Initialize all modules
        await this.initializeModules();
        
        // Setup navigation
        this.setupNavigation();
        
        // Setup mobile menu
        this.setupMobileMenu();
        
        // Start auto-refresh
        this.startAutoRefresh();
        
        console.log('Application initialized successfully!');
    },

    /**
     * Initialize all modules
     */
    async initializeModules() {
        try {
            // Initialize queue manager first (loads departments)
            await QueueManager.init();
            
            // Initialize bed manager
            await BedManager.init();
            
            // Initialize appointment manager
            await AppointmentManager.init();
            
        } catch (error) {
            console.error('Error initializing modules:', error);
        }
    },

    /**
     * Setup smooth scroll navigation
     */
    setupNavigation() {
        const navLinks = document.querySelectorAll('.nav-link, .mobile-nav-link');
        
        navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                const href = link.getAttribute('href');
                
                if (href.startsWith('#')) {
                    e.preventDefault();
                    const target = document.querySelector(href);
                    
                    if (target) {
                        const headerHeight = 70;
                        const targetPosition = target.offsetTop - headerHeight;
                        
                        window.scrollTo({
                            top: targetPosition,
                            behavior: 'smooth'
                        });
                    }
                    
                    // Close mobile menu if open
                    document.getElementById('mobileMenu').classList.remove('active');
                    
                    // Update active state
                    navLinks.forEach(l => l.classList.remove('active'));
                    link.classList.add('active');
                }
            });
        });
        
        // Update active link on scroll
        window.addEventListener('scroll', () => {
            this.updateActiveNavLink();
        });
    },

    /**
     * Update active navigation link based on scroll position
     */
    updateActiveNavLink() {
        const sections = document.querySelectorAll('.section, .hero-section');
        const navLinks = document.querySelectorAll('.nav-link');
        
        let current = '';
        
        sections.forEach(section => {
            const sectionTop = section.offsetTop - 100;
            if (window.scrollY >= sectionTop) {
                current = section.getAttribute('id');
            }
        });
        
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === `#${current}`) {
                link.classList.add('active');
            }
        });
    },

    /**
     * Setup mobile menu toggle
     */
    setupMobileMenu() {
        const mobileMenuBtn = document.getElementById('mobileMenuBtn');
        const mobileMenu = document.getElementById('mobileMenu');
        
        if (mobileMenuBtn && mobileMenu) {
            mobileMenuBtn.addEventListener('click', () => {
                mobileMenu.classList.toggle('active');
            });
            
            // Close menu when clicking outside
            document.addEventListener('click', (e) => {
                if (!mobileMenuBtn.contains(e.target) && !mobileMenu.contains(e.target)) {
                    mobileMenu.classList.remove('active');
                }
            });
        }
    },

    /**
     * Start auto-refresh for real-time updates
     */
    startAutoRefresh() {
        // Refresh every 30 seconds
        setInterval(async () => {
            await BedManager.refresh();
            await QueueManager.refresh();
        }, 30000);
    },

    /**
     * Check API health
     */
    async checkApiHealth() {
        try {
            const response = await API.dashboard.getHealth();
            return response.status === 'healthy';
        } catch (error) {
            console.error('API health check failed:', error);
            return false;
        }
    }
};

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    App.init();
});

// Expose to global scope
window.App = App;