/**
 * Base component class for all UI components
 */
class BaseComponent {
    constructor(container) {
        this.container = container;
        this.element = null;
        this.eventListeners = [];
    }

    /**
     * Create the component's DOM element
     * @returns {HTMLElement}
     */
    createElement() {
        throw new Error('createElement must be implemented by subclass');
    }

    /**
     * Render the component
     */
    render() {
        if (this.element) {
            this.destroy();
        }
        
        this.element = this.createElement();
        this.container.appendChild(this.element);
        this.attachEventListeners();
        return this.element;
    }

    /**
     * Update the component with new data
     * @param {Object} data - New data to render
     */
    update(data) {
        // Default implementation - subclasses can override
        this.render();
    }

    /**
     * Attach event listeners
     */
    attachEventListeners() {
        // Override in subclasses
    }

    /**
     * Add event listener and track it for cleanup
     * @param {HTMLElement} element 
     * @param {string} event 
     * @param {Function} handler 
     */
    addEventListener(element, event, handler) {
        element.addEventListener(event, handler);
        this.eventListeners.push({ element, event, handler });
    }

    /**
     * Show loading state
     */
    showLoading() {
        if (this.element) {
            this.element.classList.add('loading');
        }
    }

    /**
     * Hide loading state
     */
    hideLoading() {
        if (this.element) {
            this.element.classList.remove('loading');
        }
    }

    /**
     * Show the component
     */
    show() {
        if (this.element) {
            this.element.classList.remove('hidden');
        }
    }

    /**
     * Hide the component
     */
    hide() {
        if (this.element) {
            this.element.classList.add('hidden');
        }
    }

    /**
     * Destroy the component and clean up
     */
    destroy() {
        // Remove event listeners
        this.eventListeners.forEach(({ element, event, handler }) => {
            element.removeEventListener(event, handler);
        });
        this.eventListeners = [];

        // Remove DOM element
        if (this.element && this.element.parentNode) {
            this.element.parentNode.removeChild(this.element);
        }
        this.element = null;
    }

    /**
     * Create a DOM element with attributes and content
     * @param {string} tag - HTML tag name
     * @param {Object} attributes - Element attributes
     * @param {string|HTMLElement|Array} content - Element content
     * @returns {HTMLElement}
     */
    createEl(tag, attributes = {}, content = '') {
        const element = document.createElement(tag);
        
        // Set attributes
        Object.entries(attributes).forEach(([key, value]) => {
            if (key === 'className') {
                element.className = value;
            } else if (key === 'dataset') {
                Object.entries(value).forEach(([dataKey, dataValue]) => {
                    element.dataset[dataKey] = dataValue;
                });
            } else {
                element.setAttribute(key, value);
            }
        });

        // Set content
        if (typeof content === 'string') {
            element.innerHTML = content;
        } else if (content instanceof HTMLElement) {
            element.appendChild(content);
        } else if (Array.isArray(content)) {
            content.forEach(child => {
                if (typeof child === 'string') {
                    element.appendChild(document.createTextNode(child));
                } else if (child instanceof HTMLElement) {
                    element.appendChild(child);
                }
            });
        }

        return element;
    }

    /**
     * Find element within component
     * @param {string} selector 
     * @returns {HTMLElement}
     */
    find(selector) {
        return this.element ? this.element.querySelector(selector) : null;
    }

    /**
     * Find all elements within component
     * @param {string} selector 
     * @returns {NodeList}
     */
    findAll(selector) {
        return this.element ? this.element.querySelectorAll(selector) : [];
    }
}