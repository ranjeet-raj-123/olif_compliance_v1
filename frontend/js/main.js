/**
 * Main JavaScript application for the compliance module
 */

class ComplianceApp {
    constructor() {
        this.apiClient = new ApiClient();
        this.currentSession = null;
        this.components = {};
        this.init();
    }

    init() {
        console.log('Compliance Module initialized');
        this.initializeComponents();
        this.attachGlobalEventListeners();
    }

    initializeComponents() {
        const formContainer = document.getElementById('product-form-container');
        const simplifiedFormContainer = document.getElementById('simplified-form-container');
        const dashboardContainer = document.getElementById('compliance-dashboard');
        
        // Initialize product form
        if (formContainer) {
            this.productForm = new ProductForm(formContainer, this.apiClient);
            this.registerComponent('productForm', this.productForm);
            this.productForm.render();
            
            // Add sample data button for testing
            const sampleBtn = document.createElement('button');
            sampleBtn.className = 'btn btn-secondary btn-sm mt-4';
            sampleBtn.textContent = 'Fill Sample Data';
            sampleBtn.onclick = () => this.productForm.fillSampleData();
            formContainer.appendChild(sampleBtn);
        }
        
        // Initialize simplified product form
        if (simplifiedFormContainer) {
            this.simplifiedProductForm = new SimplifiedProductForm(simplifiedFormContainer, this.apiClient);
            this.registerComponent('simplifiedProductForm', this.simplifiedProductForm);
            this.simplifiedProductForm.render();
            
            // Add sample data button for testing
            const sampleBtn = document.createElement('button');
            sampleBtn.className = 'btn btn-secondary btn-sm mt-4';
            sampleBtn.textContent = 'Fill Sample Data';
            sampleBtn.onclick = () => this.simplifiedProductForm.fillSampleData();
            simplifiedFormContainer.appendChild(sampleBtn);
        }
        
        // Initialize compliance dashboard
        if (dashboardContainer) {
            this.complianceDashboard = new ComplianceDashboard(dashboardContainer, this.apiClient);
            this.registerComponent('complianceDashboard', this.complianceDashboard);
        }
        
        // Show simplified form by default
        this.navigateTo('simple-form');
        
        // Initialize navigation
        this.initializeNavigation();
    }

    initializeNavigation() {
        const simpleFormBtn = document.getElementById('nav-simple-form');
        const detailedFormBtn = document.getElementById('nav-detailed-form');
        
        if (simpleFormBtn) {
            simpleFormBtn.addEventListener('click', () => {
                this.navigateTo('simple-form');
                this.updateNavigation('simple-form');
            });
        }
        
        if (detailedFormBtn) {
            detailedFormBtn.addEventListener('click', () => {
                this.navigateTo('form');
                this.updateNavigation('form');
            });
        }
    }

    updateNavigation(activeView) {
        const simpleFormBtn = document.getElementById('nav-simple-form');
        const detailedFormBtn = document.getElementById('nav-detailed-form');
        
        // Remove active class from all buttons
        [simpleFormBtn, detailedFormBtn].forEach(btn => {
            if (btn) {
                btn.classList.remove('active');
                btn.style.background = 'transparent';
                btn.style.color = 'var(--text-secondary)';
            }
        });
        
        // Add active class to current button
        if (activeView === 'simple-form' && simpleFormBtn) {
            simpleFormBtn.classList.add('active');
            simpleFormBtn.style.background = 'var(--primary-color)';
            simpleFormBtn.style.color = 'white';
        } else if (activeView === 'form' && detailedFormBtn) {
            detailedFormBtn.classList.add('active');
            detailedFormBtn.style.background = 'var(--primary-color)';
            detailedFormBtn.style.color = 'white';
        }
    }

    createPlaceholderContent(message) {
        return `
            <div class="card">
                <div class="card-content text-center">
                    <div class="spinner mb-4"></div>
                    <p class="text-secondary">${message}</p>
                </div>
            </div>
        `;
    }

    attachGlobalEventListeners() {
        // Handle global keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + K for search (when implemented)
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                this.focusSearch();
            }
            
            // Escape to close modals/overlays
            if (e.key === 'Escape') {
                this.closeModals();
            }
        });

        // Handle window resize for responsive components
        window.addEventListener('resize', Utils.debounce(() => {
            this.handleResize();
        }, 250));

        // Handle online/offline status
        window.addEventListener('online', () => {
            Utils.showNotification('Connection restored', 'success');
        });

        window.addEventListener('offline', () => {
            Utils.showNotification('Connection lost. Some features may not work.', 'warning', 0);
        });
    }

    focusSearch() {
        const searchInput = document.querySelector('.search-input');
        if (searchInput) {
            searchInput.focus();
        }
    }

    closeModals() {
        // Close any open modals or overlays
        const modals = document.querySelectorAll('.modal.active, .overlay.active');
        modals.forEach(modal => {
            modal.classList.remove('active');
        });
    }

    handleResize() {
        // Notify components about resize
        Object.values(this.components).forEach(component => {
            if (component.handleResize) {
                component.handleResize();
            }
        });
    }

    /**
     * Set current session
     * @param {string} sessionId - Session ID
     */
    setCurrentSession(sessionId) {
        this.currentSession = sessionId;
        console.log('Current session set to:', sessionId);
    }

    /**
     * Get current session
     * @returns {string|null} - Current session ID
     */
    getCurrentSession() {
        return this.currentSession;
    }

    /**
     * Register a component
     * @param {string} name - Component name
     * @param {Object} component - Component instance
     */
    registerComponent(name, component) {
        this.components[name] = component;
    }

    /**
     * Get a registered component
     * @param {string} name - Component name
     * @returns {Object|null} - Component instance
     */
    getComponent(name) {
        return this.components[name] || null;
    }

    /**
     * Show error message to user
     * @param {Error|string} error - Error to display
     */
    showError(error) {
        let message = 'An error occurred';
        
        if (error instanceof ApiError) {
            message = error.getUserMessage();
        } else if (error instanceof Error) {
            message = error.message;
        } else if (typeof error === 'string') {
            message = error;
        }
        
        Utils.showNotification(message, 'error');
        console.error('Application error:', error);
    }

    /**
     * Show success message to user
     * @param {string} message - Success message
     */
    showSuccess(message) {
        Utils.showNotification(message, 'success');
    }

    /**
     * Show loading state
     * @param {string} message - Loading message
     */
    showLoading(message = 'Loading...') {
        const overlay = document.getElementById('loading-overlay');
        const messageEl = document.getElementById('loading-message');
        
        if (overlay && messageEl) {
            messageEl.textContent = message;
            overlay.classList.remove('hidden');
        }
    }

    /**
     * Hide loading state
     */
    hideLoading() {
        const overlay = document.getElementById('loading-overlay');
        if (overlay) {
            overlay.classList.add('hidden');
        }
    }

    /**
     * Navigate to different views
     * @param {string} view - View name
     * @param {Object} data - Optional data for the view
     */
    navigateTo(view, data = {}) {
        console.log('Navigating to:', view, data);
        
        try {
            switch (view) {
                case 'form':
                    this.showProductForm();
                    break;
                case 'simple-form':
                    this.showSimplifiedForm();
                    break;
                case 'dashboard':
                    this.showComplianceDashboard(data.sessionId, data.checklist);
                    break;
                default:
                    console.warn('Unknown view:', view);
            }
        } catch (error) {
            console.error('Navigation error:', error);
            this.showError('Navigation failed: ' + error.message);
        }
    }

    showProductForm() {
        const formContainer = document.getElementById('product-form-container');
        const simplifiedFormContainer = document.getElementById('simplified-form-container');
        const dashboardContainer = document.getElementById('compliance-dashboard');
        const navContainer = document.querySelector('.input-method-nav');
        
        if (formContainer) formContainer.style.display = 'block';
        if (simplifiedFormContainer) simplifiedFormContainer.style.display = 'none';
        if (dashboardContainer) dashboardContainer.style.display = 'none';
        if (navContainer) navContainer.style.display = 'block';
        
        this.updateNavigation('form');
    }

    showSimplifiedForm() {
        const formContainer = document.getElementById('product-form-container');
        const simplifiedFormContainer = document.getElementById('simplified-form-container');
        const dashboardContainer = document.getElementById('compliance-dashboard');
        const navContainer = document.querySelector('.input-method-nav');
        
        if (formContainer) formContainer.style.display = 'none';
        if (simplifiedFormContainer) simplifiedFormContainer.style.display = 'block';
        if (dashboardContainer) dashboardContainer.style.display = 'none';
        if (navContainer) navContainer.style.display = 'block';
        
        this.updateNavigation('simple-form');
    }

    showComplianceDashboard(sessionId, checklist = null) {
        console.log('Showing compliance dashboard:', { sessionId, hasChecklist: !!checklist });
        
        const formContainer = document.getElementById('product-form-container');
        const simplifiedFormContainer = document.getElementById('simplified-form-container');
        const dashboardContainer = document.getElementById('compliance-dashboard');
        const navContainer = document.querySelector('.input-method-nav');
        
        if (formContainer) formContainer.style.display = 'none';
        if (simplifiedFormContainer) simplifiedFormContainer.style.display = 'none';
        if (dashboardContainer) dashboardContainer.style.display = 'block';
        if (navContainer) navContainer.style.display = 'none';
        
        if (sessionId) {
            this.setCurrentSession(sessionId);
        }

        // Initialize dashboard if not already done
        if (!this.complianceDashboard) {
            console.log('Initializing compliance dashboard...');
            this.complianceDashboard = new ComplianceDashboard(dashboardContainer, this.apiClient);
            this.registerComponent('complianceDashboard', this.complianceDashboard);
        }

        // Load checklist data
        if (checklist) {
            console.log('Loading checklist with', checklist.sections?.length, 'sections');
            this.complianceDashboard.render();
            this.complianceDashboard.loadChecklist(checklist);
        } else if (sessionId) {
            this.loadChecklistFromSession(sessionId);
        }
    }

    async loadChecklistFromSession(sessionId) {
        try {
            this.showLoading('Loading compliance checklist...');
            const response = await this.apiClient.getChecklist(sessionId);
            
            if (response.success) {
                this.complianceDashboard.render();
                this.complianceDashboard.loadChecklist(response.checklist);
            } else {
                throw new Error(response.message || 'Failed to load checklist');
            }
        } catch (error) {
            this.showError(error);
            this.navigateTo('form');
        } finally {
            this.hideLoading();
        }
    }

    /**
     * Perform health check
     */
    async performHealthCheck() {
        try {
            const health = await this.apiClient.healthCheck();
            console.log('Health check:', health);
            
            if (health.status !== 'healthy') {
                Utils.showNotification('Service health check failed', 'warning');
            }
            
            return health;
        } catch (error) {
            console.error('Health check failed:', error);
            Utils.showNotification('Unable to connect to service', 'error');
            return null;
        }
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    // Load required scripts first
    const requiredScripts = [
        'js/utils/api.js',
        'js/utils/helpers.js',
        'js/components/BaseComponent.js'
    ];
    
    // Initialize the application
    try {
        window.complianceApp = new ComplianceApp();
        
        // Perform initial health check
        window.complianceApp.performHealthCheck();
        
        console.log('✅ Application initialized successfully');
        
        // Update status
        const statusEl = document.getElementById('app-status');
        if (statusEl) {
            statusEl.textContent = 'Application ready';
        }
    } catch (error) {
        console.error('❌ Application initialization failed:', error);
        if (window.Utils) {
            Utils.showNotification('Application failed to initialize', 'error');
        }
    }
});