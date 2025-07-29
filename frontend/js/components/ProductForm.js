/**
 * Product form component for inputting product details
 */
class ProductForm extends BaseComponent {
    constructor(container, apiClient) {
        super(container);
        this.apiClient = apiClient;
        this.formData = {};
        this.isSubmitting = false;
    }

    createElement() {
        const form = this.createEl('div', { className: 'card' }, [
            this.createEl('div', { className: 'card-header' }, [
                this.createEl('h2', { className: 'card-title' }, 'Product Details'),
                this.createEl('p', { className: 'card-description' }, 
                    'Enter your food product information to generate a comprehensive FSANZ compliance checklist')
            ]),
            this.createEl('form', { 
                className: 'card-content',
                id: 'product-form'
            }, this.createFormFields()),
            this.createEl('div', { className: 'card-footer' }, [
                this.createEl('button', {
                    type: 'submit',
                    className: 'btn btn-primary btn-lg',
                    id: 'submit-btn'
                }, [
                    this.createEl('span', { className: 'btn-text' }, 'Generate Compliance Checklist'),
                    this.createEl('span', { className: 'spinner hidden' })
                ])
            ])
        ]);

        return form;
    }

    createFormFields() {
        return [
            this.createFormGroup('product_name', 'Product Name', 'text', 'e.g., Probiotic Fruit Smoothie', true),
            this.createFormGroup('product_category', 'Product Category', 'select', '', true, [
                { value: '', text: 'Select a category...' },
                { value: 'Beverage', text: 'Beverage' },
                { value: 'Dairy', text: 'Dairy Products' },
                { value: 'Meat', text: 'Meat & Poultry' },
                { value: 'Seafood', text: 'Seafood' },
                { value: 'Bakery', text: 'Bakery Products' },
                { value: 'Confectionery', text: 'Confectionery' },
                { value: 'Snacks', text: 'Snacks & Convenience Foods' },
                { value: 'Supplements', text: 'Nutritional Supplements' },
                { value: 'Other', text: 'Other' }
            ]),
            this.createFormGroup('ingredients', 'Ingredients', 'textarea', 
                'List ingredients in descending order by weight, separated by commas\ne.g., Apple juice (60%), Water, Probiotic cultures, Natural flavoring', true),
            this.createFormGroup('intended_use', 'Intended Use', 'textarea', 
                'Describe how the product will be used or consumed\ne.g., Ready-to-drink beverage for daily consumption', true),
            this.createFormGroup('target_market', 'Target Market', 'text', 
                'e.g., Health-conscious adults, Children aged 5-12', true),
            this.createFormGroup('manufacturing_process', 'Manufacturing Process', 'textarea', 
                'Brief description of key manufacturing steps\ne.g., Cold-pressed juice with probiotic addition, pasteurization', true),
            this.createFormGroup('packaging_type', 'Packaging Type', 'text', 
                'e.g., Glass bottle, Plastic container, Tetra pack', true),
            this.createFormGroup('shelf_life', 'Shelf Life', 'text', 
                'e.g., 30 days refrigerated, 12 months ambient', true),
            this.createFormGroup('storage_conditions', 'Storage Conditions', 'text', 
                'e.g., Keep refrigerated at 2-4°C, Store in cool dry place', true),
            this.createFormGroup('additional_notes', 'Additional Notes', 'textarea', 
                'Any additional relevant information (optional)', false)
        ];
    }

    createFormGroup(name, label, type, placeholder, required = false, options = null) {
        const group = this.createEl('div', { className: 'form-group' });
        
        // Label
        const labelEl = this.createEl('label', {
            className: 'form-label',
            for: name
        }, label + (required ? ' *' : ''));
        group.appendChild(labelEl);

        // Input element
        let inputEl;
        if (type === 'textarea') {
            inputEl = this.createEl('textarea', {
                className: 'form-textarea',
                id: name,
                name: name,
                placeholder: placeholder,
                required: required
            });
        } else if (type === 'select') {
            inputEl = this.createEl('select', {
                className: 'form-select',
                id: name,
                name: name,
                required: required
            });
            
            options.forEach(option => {
                const optionEl = this.createEl('option', {
                    value: option.value
                }, option.text);
                inputEl.appendChild(optionEl);
            });
        } else {
            inputEl = this.createEl('input', {
                type: type,
                className: 'form-input',
                id: name,
                name: name,
                placeholder: placeholder,
                required: required
            });
        }
        
        group.appendChild(inputEl);

        // Help text
        if (placeholder && type !== 'select') {
            const helpEl = this.createEl('div', { className: 'form-help' }, 
                placeholder.split('\n')[0]);
            group.appendChild(helpEl);
        }

        return group;
    }

    attachEventListeners() {
        const form = this.find('#product-form');
        const submitBtn = this.find('#submit-btn');

        // Form submission
        this.addEventListener(form, 'submit', (e) => {
            e.preventDefault();
            this.handleSubmit();
        });

        this.addEventListener(submitBtn, 'click', (e) => {
            e.preventDefault();
            this.handleSubmit();
        });

        // Real-time validation
        const inputs = this.findAll('input, textarea, select');
        inputs.forEach(input => {
            this.addEventListener(input, 'blur', () => {
                this.validateField(input);
            });

            this.addEventListener(input, 'input', () => {
                this.clearFieldError(input);
            });
        });
    }

    validateField(field) {
        const value = field.value.trim();
        const isRequired = field.hasAttribute('required');
        
        this.clearFieldError(field);

        if (isRequired && !value) {
            this.showFieldError(field, 'This field is required');
            return false;
        }

        // Special validation for ingredients
        if (field.name === 'ingredients' && value) {
            const ingredients = value.split(',').map(i => i.trim()).filter(i => i);
            if (ingredients.length === 0) {
                this.showFieldError(field, 'Please provide at least one ingredient');
                return false;
            }
        }

        return true;
    }

    showFieldError(field, message) {
        this.clearFieldError(field);
        const errorEl = this.createEl('div', { className: 'form-error' }, message);
        field.parentNode.appendChild(errorEl);
        field.style.borderColor = 'var(--error-color)';
    }

    clearFieldError(field) {
        const existingError = field.parentNode.querySelector('.form-error');
        if (existingError) {
            existingError.remove();
        }
        field.style.borderColor = '';
    }

    validateForm() {
        const form = this.find('#product-form');
        const inputs = form.querySelectorAll('input, textarea, select');
        let isValid = true;

        inputs.forEach(input => {
            if (!this.validateField(input)) {
                isValid = false;
            }
        });

        return isValid;
    }

    collectFormData() {
        const form = this.find('#product-form');
        const formData = new FormData(form);
        const data = {};

        for (let [key, value] of formData.entries()) {
            if (key === 'ingredients') {
                // Convert ingredients string to array
                data[key] = value.split(',').map(i => i.trim()).filter(i => i);
            } else {
                data[key] = value.trim();
            }
        }

        return data;
    }

    async handleSubmit() {
        if (this.isSubmitting) return;

        // Validate form
        if (!this.validateForm()) {
            Utils.showNotification('Please fix the errors in the form', 'error');
            return;
        }

        this.isSubmitting = true;
        this.showSubmitLoading();

        try {
            const productDetails = this.collectFormData();
            console.log('Submitting product details:', productDetails);

            console.log('Sending API request...');
            const response = await this.apiClient.generateCompliance(productDetails);
            console.log('API response received:', response);
            
            if (response.success) {
                Utils.showNotification('Compliance checklist generated successfully!', 'success');
                
                console.log('Navigating to dashboard with:', {
                    sessionId: response.session_id,
                    sections: response.checklist?.sections?.length
                });
                
                // Navigate to dashboard
                window.complianceApp.navigateTo('dashboard', { 
                    sessionId: response.session_id,
                    checklist: response.checklist 
                });
            } else {
                throw new Error(response.message || 'Failed to generate compliance checklist');
            }

        } catch (error) {
            console.error('Form submission error:', error);
            window.complianceApp.showError(error);
        } finally {
            this.isSubmitting = false;
            this.hideSubmitLoading();
        }
    }

    showSubmitLoading() {
        const btn = this.find('#submit-btn');
        const btnText = btn.querySelector('.btn-text');
        const spinner = btn.querySelector('.spinner');
        
        btn.disabled = true;
        btnText.textContent = 'Generating Checklist...';
        spinner.classList.remove('hidden');
    }

    hideSubmitLoading() {
        const btn = this.find('#submit-btn');
        const btnText = btn.querySelector('.btn-text');
        const spinner = btn.querySelector('.spinner');
        
        btn.disabled = false;
        btnText.textContent = 'Generate Compliance Checklist';
        spinner.classList.add('hidden');
    }

    // Pre-fill form with sample data for testing
    fillSampleData() {
        const sampleData = {
            product_name: 'Probiotic Fruit Smoothie',
            product_category: 'Beverage',
            ingredients: 'Apple juice (60%), Water (25%), Probiotic cultures (Lactobacillus acidophilus), Prebiotic fiber (inulin), Natural apple flavoring, Vitamin C',
            intended_use: 'Ready-to-drink probiotic beverage for daily consumption to support digestive health',
            target_market: 'Health-conscious adults aged 25-55',
            manufacturing_process: 'Cold-pressed apple juice extraction, sterile water addition, controlled probiotic culture inoculation, aseptic packaging in glass bottles',
            packaging_type: 'Glass bottle (330ml) with tamper-evident closure',
            shelf_life: '30 days when refrigerated',
            storage_conditions: 'Keep refrigerated at 2-4°C, do not freeze',
            additional_notes: 'Product contains live probiotic cultures with minimum 10^6 CFU/mL at end of shelf life. No added sugars, naturally sweetened with fruit juice only.'
        };

        Object.entries(sampleData).forEach(([key, value]) => {
            const field = this.find(`[name="${key}"]`);
            if (field) {
                field.value = value;
            }
        });
    }
}

window.ProductForm = ProductForm;