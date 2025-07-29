/**
 * Simplified product form component for quick compliance analysis
 */
class SimplifiedProductForm extends BaseComponent {
    constructor(container, apiClient) {
        super(container);
        this.apiClient = apiClient;
        this.isSubmitting = false;
        this.maxLength = 2000;
        this.minLength = 10;
    }

    createElement() {
        const form = this.createEl('div', { className: 'card simplified-form' }, [
            this.createEl('div', { className: 'card-header' }, [
                this.createEl('h2', { className: 'card-title' }, 'Quick Compliance Analysis'),
                this.createEl('p', { className: 'card-description' }, 
                    'Simply describe your food product and we\'ll generate a comprehensive FSANZ compliance checklist automatically')
            ]),
            this.createEl('div', { className: 'card-content' }, [
                this.createFormGroup(),
                this.createEnhancementOptions(),
                this.createExampleSection()
            ]),
            this.createEl('div', { className: 'card-footer' }, [
                this.createEl('button', {
                    type: 'submit',
                    className: 'btn btn-primary btn-lg',
                    id: 'submit-btn'
                }, [
                    this.createEl('span', { className: 'btn-text' }, 'Generate Compliance Checklist'),
                    this.createEl('span', { className: 'spinner hidden' })
                ]),
                this.createEl('button', {
                    type: 'button',
                    className: 'btn btn-secondary',
                    id: 'detailed-form-btn'
                }, 'Use Detailed Form Instead')
            ])
        ]);

        return form;
    }

    createFormGroup() {
        const group = this.createEl('div', { className: 'form-group' });
        
        // Label with character count
        const labelContainer = this.createEl('div', { className: 'label-container' });
        const label = this.createEl('label', {
            className: 'form-label',
            for: 'product-description'
        }, 'Product Description *');
        
        const charCount = this.createEl('span', {
            className: 'char-count',
            id: 'char-count'
        }, `0/${this.maxLength}`);
        
        labelContainer.appendChild(label);
        labelContainer.appendChild(charCount);
        group.appendChild(labelContainer);

        // Textarea
        const textarea = this.createEl('textarea', {
            className: 'form-textarea simplified-textarea',
            id: 'product-description',
            name: 'product_description',
            placeholder: 'Describe your food product here...\n\nFor example:\n"Gin and tonic ready-to-drink beverage in glass bottles, containing premium gin, tonic water, natural flavoring, and citrus extracts. Intended for adult consumers, refrigerated storage, 6-month shelf life."\n\nOr simply:\n"Organic probiotic smoothie for health-conscious adults"',
            required: true,
            maxlength: this.maxLength,
            rows: 8
        });
        group.appendChild(textarea);

        // Help text
        const helpText = this.createEl('div', { className: 'form-help' }, [
            this.createEl('div', { className: 'help-item' }, '💡 Include key details like ingredients, packaging, target market, and storage requirements'),
            this.createEl('div', { className: 'help-item' }, '🎯 The more details you provide, the more accurate your compliance checklist will be'),
            this.createEl('div', { className: 'help-item' }, '⚡ Don\'t worry about perfect formatting - our AI will understand your description')
        ]);
        group.appendChild(helpText);

        return group;
    }

    createEnhancementOptions() {
        const section = this.createEl('div', { className: 'enhancement-section' });
        
        const title = this.createEl('h4', { className: 'section-title' }, 'Analysis Options');
        section.appendChild(title);

        // Enhancement level
        const levelGroup = this.createEl('div', { className: 'option-group' });
        const levelLabel = this.createEl('label', { className: 'option-label' }, 'Analysis Detail Level:');
        
        const levelSelect = this.createEl('select', {
            className: 'form-select compact',
            id: 'enhancement-level',
            name: 'enhancement_level'
        });
        
        const levelOptions = [
            { value: 'basic', text: 'Basic - Essential requirements only' },
            { value: 'standard', text: 'Standard - Comprehensive analysis (recommended)' },
            { value: 'comprehensive', text: 'Comprehensive - Detailed with all considerations' }
        ];
        
        levelOptions.forEach(option => {
            const optionEl = this.createEl('option', {
                value: option.value,
                selected: option.value === 'standard'
            }, option.text);
            levelSelect.appendChild(optionEl);
        });
        
        levelGroup.appendChild(levelLabel);
        levelGroup.appendChild(levelSelect);
        section.appendChild(levelGroup);

        // Include assumptions checkbox
        const assumptionsGroup = this.createEl('div', { className: 'option-group checkbox-group' });
        const checkbox = this.createEl('input', {
            type: 'checkbox',
            id: 'include-assumptions',
            name: 'include_assumptions',
            checked: true
        });
        
        const checkboxLabel = this.createEl('label', {
            className: 'checkbox-label',
            for: 'include-assumptions'
        }, 'Include assumptions made during analysis');
        
        assumptionsGroup.appendChild(checkbox);
        assumptionsGroup.appendChild(checkboxLabel);
        section.appendChild(assumptionsGroup);

        return section;
    }

    createExampleSection() {
        const section = this.createEl('div', { className: 'examples-section collapsed', id: 'examples-section' });
        
        const toggle = this.createEl('button', {
            type: 'button',
            className: 'examples-toggle',
            id: 'examples-toggle'
        }, [
            this.createEl('span', {}, 'View Example Descriptions'),
            this.createEl('span', { className: 'toggle-icon' }, '▼')
        ]);
        
        const content = this.createEl('div', { className: 'examples-content' }, [
            this.createEl('h5', {}, 'Example Product Descriptions:'),
            this.createEl('div', { className: 'example-item' }, [
                this.createEl('strong', {}, 'Beverage Example:'),
                this.createEl('p', {}, '"Premium gin and tonic ready-to-drink cocktail in 330ml glass bottles. Contains London dry gin, premium tonic water, natural quinine, citrus extracts, and carbonation. Target market is adults 25-45, requires refrigeration, 12-month shelf life."')
            ]),
            this.createEl('div', { className: 'example-item' }, [
                this.createEl('strong', {}, 'Food Example:'),
                this.createEl('p', {}, '"Organic protein energy bar with almonds, dates, whey protein isolate, and dark chocolate chips. Individually wrapped for on-the-go consumption, targeting fitness enthusiasts and busy professionals. Ambient storage, 18-month shelf life."')
            ]),
            this.createEl('div', { className: 'example-item' }, [
                this.createEl('strong', {}, 'Simple Example:'),
                this.createEl('p', {}, '"Probiotic yogurt drink for digestive health"')
            ])
        ]);
        
        section.appendChild(toggle);
        section.appendChild(content);
        
        return section;
    }

    attachEventListeners() {
        const textarea = this.find('#product-description');
        const submitBtn = this.find('#submit-btn');
        const detailedFormBtn = this.find('#detailed-form-btn');
        const examplesToggle = this.find('#examples-toggle');
        const charCount = this.find('#char-count');

        // Character count update
        this.addEventListener(textarea, 'input', () => {
            this.updateCharacterCount();
            this.validateInput();
        });

        // Form submission
        this.addEventListener(submitBtn, 'click', (e) => {
            e.preventDefault();
            this.handleSubmit();
        });

        // Switch to detailed form
        this.addEventListener(detailedFormBtn, 'click', (e) => {
            e.preventDefault();
            window.complianceApp.navigateTo('form');
        });

        // Examples toggle
        this.addEventListener(examplesToggle, 'click', (e) => {
            e.preventDefault();
            this.toggleExamples();
        });

        // Example click handlers
        const examples = this.findAll('.example-item p');
        examples.forEach(example => {
            this.addEventListener(example, 'click', () => {
                textarea.value = example.textContent.replace(/"/g, '');
                this.updateCharacterCount();
                this.validateInput();
                this.toggleExamples(); // Close examples after selection
            });
        });

        // Real-time validation
        this.addEventListener(textarea, 'blur', () => {
            this.validateInput();
        });
    }

    updateCharacterCount() {
        const textarea = this.find('#product-description');
        const charCount = this.find('#char-count');
        const currentLength = textarea.value.length;
        
        charCount.textContent = `${currentLength}/${this.maxLength}`;
        
        // Update styling based on length
        if (currentLength > this.maxLength * 0.9) {
            charCount.classList.add('warning');
        } else {
            charCount.classList.remove('warning');
        }
        
        if (currentLength >= this.maxLength) {
            charCount.classList.add('error');
        } else {
            charCount.classList.remove('error');
        }
    }

    validateInput() {
        const textarea = this.find('#product-description');
        const value = textarea.value.trim();
        const submitBtn = this.find('#submit-btn');
        
        this.clearFieldError(textarea);
        
        if (value.length < this.minLength) {
            if (value.length > 0) {
                this.showFieldError(textarea, `Please provide at least ${this.minLength} characters for a meaningful description`);
            }
            submitBtn.disabled = true;
            return false;
        }
        
        if (value.length > this.maxLength) {
            this.showFieldError(textarea, `Description is too long. Please keep it under ${this.maxLength} characters`);
            submitBtn.disabled = true;
            return false;
        }
        
        submitBtn.disabled = false;
        return true;
    }

    showFieldError(field, message) {
        this.clearFieldError(field);
        const errorEl = this.createEl('div', { className: 'form-error' }, message);
        field.parentNode.appendChild(errorEl);
        field.classList.add('error');
    }

    clearFieldError(field) {
        const existingError = field.parentNode.querySelector('.form-error');
        if (existingError) {
            existingError.remove();
        }
        field.classList.remove('error');
    }

    toggleExamples() {
        const section = this.find('#examples-section');
        const toggle = this.find('#examples-toggle');
        const icon = toggle.querySelector('.toggle-icon');
        
        section.classList.toggle('collapsed');
        
        if (section.classList.contains('collapsed')) {
            toggle.querySelector('span').textContent = 'View Example Descriptions';
            icon.textContent = '▼';
        } else {
            toggle.querySelector('span').textContent = 'Hide Examples';
            icon.textContent = '▲';
        }
    }

    async handleSubmit() {
        if (this.isSubmitting) return;

        // Validate input
        if (!this.validateInput()) {
            Utils.showNotification('Please provide a valid product description', 'error');
            return;
        }

        this.isSubmitting = true;
        this.showSubmitLoading();

        try {
            const description = this.find('#product-description').value.trim();
            const enhancementLevel = this.find('#enhancement-level').value;
            const includeAssumptions = this.find('#include-assumptions').checked;

            console.log('Submitting simplified product description:', {
                description: description.substring(0, 100) + '...',
                enhancementLevel,
                includeAssumptions
            });

            const response = await this.apiClient.generateSimpleCompliance(
                description,
                enhancementLevel,
                includeAssumptions
            );
            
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
            console.error('Simplified form submission error:', error);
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
        btnText.textContent = 'Analyzing Product...';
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

    // Pre-fill with sample data for testing
    fillSampleData() {
        const sampleDescription = 'Premium gin and tonic ready-to-drink cocktail in 330ml glass bottles. Contains London dry gin, premium tonic water, natural quinine, citrus extracts, and carbonation. Target market is adults 25-45, requires refrigeration, 12-month shelf life.';
        
        const textarea = this.find('#product-description');
        textarea.value = sampleDescription;
        this.updateCharacterCount();
        this.validateInput();
    }
}

window.SimplifiedProductForm = SimplifiedProductForm;