/**
 * API utility functions for communicating with the backend
 */
class ApiClient {
    constructor(baseUrl = '/api') {
        this.baseUrl = baseUrl;
    }

    /**
     * Make an API request
     * @param {string} endpoint - API endpoint
     * @param {Object} options - Request options
     * @returns {Promise<Object>} - API response
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };

        try {
            const response = await fetch(url, config);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new ApiError(
                    errorData.detail || `HTTP ${response.status}: ${response.statusText}`,
                    response.status,
                    errorData
                );
            }

            return await response.json();
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            
            // Network or other errors
            throw new ApiError(
                error.message || 'Network error occurred',
                0,
                { originalError: error }
            );
        }
    }

    /**
     * Generate compliance checklist
     * @param {Object} productDetails - Product details for compliance analysis
     * @returns {Promise<Object>} - Generated checklist response
     */
    async generateCompliance(productDetails) {
        return this.request('/compliance/generate', {
            method: 'POST',
            body: JSON.stringify({ product_details: productDetails })
        });
    }

    /**
     * Generate compliance checklist from simplified description
     * @param {string} productDescription - Free-form product description
     * @param {string} enhancementLevel - Level of analysis detail (basic, standard, comprehensive)
     * @param {boolean} includeAssumptions - Whether to include assumptions made
     * @returns {Promise<Object>} - Generated checklist response
     */
    async generateSimpleCompliance(productDescription, enhancementLevel = 'standard', includeAssumptions = true) {
        return this.request('/compliance/generate-simple', {
            method: 'POST',
            body: JSON.stringify({
                product_description: productDescription,
                enhancement_level: enhancementLevel,
                include_assumptions: includeAssumptions
            })
        });
    }

    /**
     * Get compliance checklist by session ID
     * @param {string} sessionId - Session ID
     * @returns {Promise<Object>} - Checklist data
     */
    async getChecklist(sessionId) {
        return this.request(`/compliance/checklist/${sessionId}`);
    }

    /**
     * Update compliance item status
     * @param {string} sessionId - Session ID
     * @param {string} itemId - Item ID
     * @param {boolean} completed - Completion status
     * @returns {Promise<Object>} - Update response
     */
    async updateItem(sessionId, itemId, completed) {
        return this.request('/compliance/item/update', {
            method: 'PUT',
            body: JSON.stringify({
                session_id: sessionId,
                item_id: itemId,
                completed: completed
            })
        });
    }

    /**
     * Export compliance checklist to PDF
     * @param {string} sessionId - Session ID
     * @returns {Promise<Object>} - Export response
     */
    async exportPDF(sessionId) {
        return this.request('/compliance/export', {
            method: 'POST',
            body: JSON.stringify({
                session_id: sessionId,
                format: 'pdf'
            })
        });
    }

    /**
     * Get PDF download URL
     * @param {string} sessionId - Session ID
     * @returns {string} - Download URL
     */
    getPDFDownloadUrl(sessionId) {
        return `${this.baseUrl}/compliance/download/${sessionId}`;
    }

    /**
     * List active sessions
     * @returns {Promise<Object>} - Sessions list
     */
    async listSessions() {
        return this.request('/compliance/sessions');
    }

    /**
     * Delete a session
     * @param {string} sessionId - Session ID to delete
     * @returns {Promise<Object>} - Deletion response
     */
    async deleteSession(sessionId) {
        return this.request(`/compliance/session/${sessionId}`, {
            method: 'DELETE'
        });
    }

    /**
     * Health check
     * @returns {Promise<Object>} - Health status
     */
    async healthCheck() {
        return this.request('/compliance/health');
    }
}

/**
 * Custom API Error class
 */
class ApiError extends Error {
    constructor(message, status = 0, data = {}) {
        super(message);
        this.name = 'ApiError';
        this.status = status;
        this.data = data;
    }

    /**
     * Check if error is a client error (4xx)
     */
    isClientError() {
        return this.status >= 400 && this.status < 500;
    }

    /**
     * Check if error is a server error (5xx)
     */
    isServerError() {
        return this.status >= 500 && this.status < 600;
    }

    /**
     * Check if error is a network error
     */
    isNetworkError() {
        return this.status === 0;
    }

    /**
     * Get user-friendly error message
     */
    getUserMessage() {
        if (this.isNetworkError()) {
            return 'Unable to connect to the server. Please check your internet connection.';
        }
        
        if (this.status === 404) {
            return 'The requested resource was not found.';
        }
        
        if (this.status === 422) {
            return 'Please check your input data and try again.';
        }
        
        if (this.isServerError()) {
            return 'A server error occurred. Please try again later.';
        }
        
        return this.message;
    }
}

// Export for use in other modules
window.ApiClient = ApiClient;
window.ApiError = ApiError;