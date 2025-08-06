/**
 * Compliance dashboard component for displaying and managing compliance checklists
 */
class ComplianceDashboard extends BaseComponent {
    constructor(container, apiClient) {
        super(container);
        this.apiClient = apiClient;
        this.checklist = null;
        this.currentSection = 0;
        this.searchTerm = '';
        this.filterStatus = 'priority'; // priority, critical, pending, completed, all
    }

    createElement() {
        return this.createEl('div', { className: 'compliance-dashboard' }, [
            this.createDashboardHeader(),
            this.createProgressOverview(),
            this.createControlsBar(),
            this.createSectionTabs(),
            this.createSectionContent(),
            this.createExportSection()
        ]);
    }

    createDashboardHeader() {
        return this.createEl('div', { className: 'card mb-6' }, [
            this.createEl('div', { className: 'card-header' }, [
                this.createEl('div', { className: 'grid grid-cols-2' }, [
                    this.createEl('div', {}, [
                        this.createEl('h2', { className: 'card-title' }, 'FSANZ Compliance Checklist'),
                        this.createEl('p', { className: 'card-description', id: 'product-name' }, 'Loading...')
                    ]),
                    this.createEl('div', { className: 'text-right' }, [
                        this.createEl('button', {
                            className: 'btn btn-secondary btn-sm',
                            id: 'back-to-form-btn'
                        }, 'New Product'),
                        this.createEl('button', {
                            className: 'btn btn-primary btn-sm ml-2',
                            id: 'export-pdf-btn'
                        }, 'Export PDF')
                    ])
                ])
            ])
        ]);
    }

    createProgressOverview() {
        return this.createEl('div', { className: 'priority-actions-panel' }, [
            this.createEl('div', { className: 'priority-actions-title' }, [
                this.createEl('span', {}, '🎯'),
                this.createEl('span', {}, 'Priority Actions')
            ]),
            this.createEl('div', { className: 'priority-stats' }, [
                this.createEl('div', { className: 'priority-stat' }, [
                    this.createEl('div', { 
                        className: 'priority-stat-number',
                        id: 'critical-items',
                        style: 'color: var(--priority-critical)'
                    }, '0'),
                    this.createEl('div', { className: 'priority-stat-label' }, 'Critical')
                ]),
                this.createEl('div', { className: 'priority-stat' }, [
                    this.createEl('div', { 
                        className: 'priority-stat-number',
                        id: 'important-items',
                        style: 'color: var(--priority-important)'
                    }, '0'),
                    this.createEl('div', { className: 'priority-stat-label' }, 'Important')
                ]),
                this.createEl('div', { className: 'priority-stat' }, [
                    this.createEl('div', { 
                        className: 'priority-stat-number',
                        id: 'completed-items',
                        style: 'color: var(--priority-completed)'
                    }, '0'),
                    this.createEl('div', { className: 'priority-stat-label' }, 'Completed')
                ]),
                this.createEl('div', { className: 'priority-stat' }, [
                    this.createEl('div', { 
                        className: 'priority-stat-number text-primary',
                        id: 'overall-percentage'
                    }, '0%'),
                    this.createEl('div', { className: 'priority-stat-label' }, 'Overall')
                ])
            ]),
            this.createEl('div', { className: 'progress mt-4' }, [
                this.createEl('div', { 
                    className: 'progress-bar',
                    id: 'overall-progress-bar',
                    style: 'width: 0%'
                })
            ])
        ]);
    }

    createControlsBar() {
        return this.createEl('div', { className: 'card mb-6' }, [
            this.createEl('div', { className: 'card-content' }, [
                this.createEl('div', { className: 'grid grid-cols-1 mb-4' }, [
                    this.createEl('div', { className: 'filter-buttons' }, [
                        this.createEl('button', {
                            className: 'btn btn-sm filter-btn active',
                            id: 'filter-priority',
                            dataset: { filter: 'priority' }
                        }, '🎯 Priority Items'),
                        this.createEl('button', {
                            className: 'btn btn-sm btn-secondary filter-btn',
                            id: 'filter-critical',
                            dataset: { filter: 'critical' }
                        }, '🔴 Critical Only'),
                        this.createEl('button', {
                            className: 'btn btn-sm btn-secondary filter-btn',
                            id: 'filter-pending',
                            dataset: { filter: 'pending' }
                        }, '⏳ Pending'),
                        this.createEl('button', {
                            className: 'btn btn-sm btn-secondary filter-btn',
                            id: 'filter-all',
                            dataset: { filter: 'all' }
                        }, '📋 All Items')
                    ])
                ]),
                this.createEl('div', { className: 'grid grid-cols-1' }, [
                    this.createEl('div', {}, [
                        this.createEl('input', {
                            type: 'text',
                            className: 'form-input search-input',
                            id: 'search-input',
                            placeholder: 'Search compliance items...'
                        })
                    ])
                ])
            ])
        ]);
    }

    createSectionTabs() {
        return this.createEl('div', { className: 'tabs mb-6' }, [
            this.createEl('ul', { 
                className: 'tab-list',
                id: 'section-tabs'
            })
        ]);
    }

    createSectionContent() {
        return this.createEl('div', { 
            className: 'section-content',
            id: 'section-content'
        });
    }

    createExportSection() {
        return this.createEl('div', { className: 'card mt-6' }, [
            this.createEl('div', { className: 'card-content text-center' }, [
                this.createEl('h3', { className: 'mb-4' }, 'Export Your Compliance Checklist'),
                this.createEl('p', { className: 'text-secondary mb-4' }, 
                    'Generate a professional PDF report with all compliance requirements and current progress.'),
                this.createEl('button', {
                    className: 'btn btn-success btn-lg',
                    id: 'export-pdf-main-btn'
                }, [
                    this.createEl('span', {}, 'Download PDF Report'),
                    this.createEl('span', { className: 'spinner hidden' })
                ])
            ])
        ]);
    }

    attachEventListeners() {
        // Back to form button
        const backBtn = this.find('#back-to-form-btn');
        this.addEventListener(backBtn, 'click', () => {
            window.complianceApp.navigateTo('form');
        });

        // Export buttons
        const exportBtns = this.findAll('#export-pdf-btn, #export-pdf-main-btn');
        exportBtns.forEach(btn => {
            this.addEventListener(btn, 'click', () => {
                this.handleExportPDF();
            });
        });

        // Search input
        const searchInput = this.find('#search-input');
        this.addEventListener(searchInput, 'input', Utils.debounce(() => {
            this.searchTerm = searchInput.value.toLowerCase();
            this.filterAndDisplayItems();
        }, 300));

        // Filter buttons
        const filterButtons = this.findAll('.filter-btn');
        filterButtons.forEach(btn => {
            this.addEventListener(btn, 'click', (e) => {
                // Update active state
                filterButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                
                // Update filter
                this.filterStatus = btn.dataset.filter;
                this.filterAndDisplayItems();
            });
        });

        // Section tabs (will be added dynamically)
        const tabContainer = this.find('#section-tabs');
        this.addEventListener(tabContainer, 'click', (e) => {
            e.preventDefault();
            const button = e.target.closest('.tab-button');
            if (button && button.dataset.section) {
                const sectionIndex = parseInt(button.dataset.section);
                this.switchToSection(sectionIndex);
            }
        });
    }

    loadChecklist(checklist) {
        this.checklist = checklist;
        this.updateDisplay();
    }

    updateDisplay() {
        if (!this.checklist) return;

        // Update header
        const productName = this.find('#product-name');
        productName.textContent = this.checklist.product_name;

        // Update progress overview
        this.updateProgressOverview();

        // Create section tabs
        this.createSectionTabsContent();

        // Display first section
        this.switchToSection(0);
    }

    updateProgressOverview() {
        const totalItems = this.checklist.sections.reduce((sum, section) => sum + section.items.length, 0);
        const completedItems = this.checklist.sections.reduce((sum, section) => 
            sum + section.items.filter(item => item.completed).length, 0);
        
        // Count items by priority (using is_critical as fallback for priority)
        const criticalItems = this.checklist.sections.reduce((sum, section) => 
            sum + section.items.filter(item => 
                (item.priority === 'critical') || (item.is_critical && !item.completed)
            ).length, 0);
        
        const importantItems = this.checklist.sections.reduce((sum, section) => 
            sum + section.items.filter(item => 
                (item.priority === 'important') || (!item.is_critical && !item.completed && item.implementation_date)
            ).length, 0);

        const overallPercentage = totalItems > 0 ? (completedItems / totalItems) * 100 : 0;

        // Update display
        this.find('#overall-percentage').textContent = `${Math.round(overallPercentage)}%`;
        this.find('#completed-items').textContent = completedItems;
        this.find('#critical-items').textContent = criticalItems;
        this.find('#important-items').textContent = importantItems;
        this.find('#overall-progress-bar').style.width = `${overallPercentage}%`;
    }

    createSectionTabsContent() {
        const tabContainer = this.find('#section-tabs');
        tabContainer.innerHTML = '';

        this.checklist.sections.forEach((section, index) => {
            const completedCount = section.items.filter(item => item.completed).length;
            const totalCount = section.items.length;
            const percentage = totalCount > 0 ? (completedCount / totalCount) * 100 : 0;

            const tab = this.createEl('li', {}, [
                this.createEl('button', {
                    className: `tab-button ${index === this.currentSection ? 'active' : ''}`,
                    dataset: { section: index }
                }, [
                    this.createEl('div', {}, section.title),
                    this.createEl('div', { className: 'text-xs text-secondary' }, 
                        `${completedCount}/${totalCount} (${Math.round(percentage)}%)`)
                ])
            ]);

            tabContainer.appendChild(tab);
        });
    }

    switchToSection(sectionIndex) {
        this.currentSection = sectionIndex;
        
        // Update tab active state
        const tabs = this.findAll('.tab-button');
        tabs.forEach((tab, index) => {
            tab.classList.toggle('active', index === sectionIndex);
        });

        // Display section content
        this.displaySectionContent();
    }

    displaySectionContent() {
        const section = this.checklist.sections[this.currentSection];
        const container = this.find('#section-content');
        
        if (!section || section.items.length === 0) {
            container.innerHTML = `
                <div class="card">
                    <div class="card-content text-center">
                        <p class="text-secondary">No compliance items in this section.</p>
                    </div>
                </div>
            `;
            return;
        }

        // Filter items based on search and filter
        const filteredItems = this.filterItems(section.items);

        container.innerHTML = `
            <div class="card">
                <div class="card-header">
                    <h3 class="card-title">${section.title}</h3>
                    <p class="card-description">
                        ${filteredItems.length} of ${section.items.length} items shown
                        ${this.searchTerm || this.filterStatus !== 'all' ? ' (filtered)' : ''}
                    </p>
                </div>
                <div class="card-content">
                    ${filteredItems.map(item => this.createItemHTML(item)).join('')}
                </div>
            </div>
        `;

        // Attach item event listeners
        this.attachItemEventListeners();
    }

    filterItems(items) {
        return items.filter(item => {
            // Search filter
            if (this.searchTerm) {
                const searchableText = `${item.requirement} ${item.description} ${item.standard_number}`.toLowerCase();
                if (!searchableText.includes(this.searchTerm)) {
                    return false;
                }
            }

            // Priority-based filter
            const priority = this.getItemPriority(item);
            
            switch (this.filterStatus) {
                case 'priority':
                    // Show critical and important items only
                    return priority === 'critical' || priority === 'important';
                case 'critical':
                    return priority === 'critical';
                case 'pending':
                    return !item.completed;
                case 'completed':
                    return item.completed;
                case 'all':
                default:
                    return true;
            }
        });
    }

    filterAndDisplayItems() {
        this.displaySectionContent();
    }

    createItemHTML(item) {
        // Determine priority class and badge
        const priority = this.getItemPriority(item);
        const priorityBadge = `<span class="priority-badge ${priority}">${priority.toUpperCase()}</span>`;
        
        const standardInfo = item.standard_number !== 'N/A' ? 
            `<strong>Standard ${item.standard_number}:</strong> ` : '';

        const details = [];
        if (item.limits) details.push(`<strong>Limits:</strong> ${item.limits}`);
        if (item.testing_method) details.push(`<strong>Testing:</strong> ${item.testing_method}`);
        if (item.implementation_date) details.push(`<strong>Implementation:</strong> ${item.implementation_date}`);

        return `
            <div class="compliance-item ${priority}" 
                 data-item-id="${item.id}"
                 data-priority="${priority}">
                <div class="item-header">
                    <label class="checkbox-label">
                        <input type="checkbox" 
                               class="item-checkbox" 
                               data-item-id="${item.id}"
                               ${item.completed ? 'checked' : ''}>
                        <span class="checkbox-custom"></span>
                        <span class="item-title">
                            ${standardInfo}${Utils.escapeHtml(item.requirement)}
                            ${priorityBadge}
                        </span>
                    </label>
                </div>
                <div class="item-content" style="display: ${priority === 'standard' ? 'none' : 'block'}">
                    <div class="item-description">
                        ${Utils.escapeHtml(item.description).replace(/\n/g, '<br>')}
                    </div>
                    ${details.length > 0 ? `
                        <div class="item-details">
                            ${details.map(detail => `<div class="detail-item">${detail}</div>`).join('')}
                        </div>
                    ` : ''}
                </div>
                <div class="item-toggle" onclick="ComplianceDashboard.toggleItemDetails(this)">
                    <span class="toggle-text">${priority === 'standard' ? 'Show Details' : 'Hide Details'}</span>
                </div>
            </div>
        `;
    }

    getItemPriority(item) {
        if (item.completed) return 'completed';
        if (item.priority) return item.priority;
        if (item.is_critical) return 'critical';
        if (item.implementation_date) return 'important';
        return 'standard';
    }

    static toggleItemDetails(toggleElement) {
        const itemContent = toggleElement.parentElement.querySelector('.item-content');
        const toggleText = toggleElement.querySelector('.toggle-text');
        
        if (itemContent.style.display === 'none') {
            itemContent.style.display = 'block';
            toggleText.textContent = 'Hide Details';
        } else {
            itemContent.style.display = 'none';
            toggleText.textContent = 'Show Details';
        }
    }

    attachItemEventListeners() {
        const checkboxes = this.findAll('.item-checkbox');
        checkboxes.forEach(checkbox => {
            this.addEventListener(checkbox, 'change', (e) => {
                this.handleItemToggle(e.target.dataset.itemId, e.target.checked);
            });
        });
    }

    async handleItemToggle(itemId, completed) {
        try {
            const response = await this.apiClient.updateItem(
                this.checklist.session_id, 
                itemId, 
                completed
            );

            if (response.success) {
                // Update local checklist data
                this.updateLocalItemStatus(itemId, completed);
                
                // Update displays
                this.updateProgressOverview();
                this.createSectionTabsContent();
                
                // Show visual feedback
                const itemEl = this.find(`[data-item-id="${itemId}"]`);
                if (itemEl) {
                    itemEl.classList.toggle('completed', completed);
                }

                Utils.showNotification(
                    completed ? 'Item marked as complete' : 'Item marked as incomplete', 
                    'success', 
                    2000
                );
            } else {
                throw new Error(response.message || 'Failed to update item');
            }

        } catch (error) {
            console.error('Error updating item:', error);
            
            // Revert checkbox state
            const checkbox = this.find(`[data-item-id="${itemId}"]`);
            if (checkbox) {
                checkbox.checked = !completed;
            }
            
            window.complianceApp.showError(error);
        }
    }

    updateLocalItemStatus(itemId, completed) {
        for (let section of this.checklist.sections) {
            const item = section.items.find(item => item.id === itemId);
            if (item) {
                item.completed = completed;
                
                // Recalculate section completion
                const completedCount = section.items.filter(item => item.completed).length;
                section.completion_percentage = (completedCount / section.items.length) * 100;
                
                // Recalculate overall completion
                const totalItems = this.checklist.sections.reduce((sum, s) => sum + s.items.length, 0);
                const totalCompleted = this.checklist.sections.reduce((sum, s) => 
                    sum + s.items.filter(item => item.completed).length, 0);
                this.checklist.overall_completion = (totalCompleted / totalItems) * 100;
                
                break;
            }
        }
    }

    async handleExportPDF() {
        const exportBtns = this.findAll('#export-pdf-btn, #export-pdf-main-btn');
        
        try {
            // Show loading state
            exportBtns.forEach(btn => {
                btn.disabled = true;
                const spinner = btn.querySelector('.spinner');
                if (spinner) spinner.classList.remove('hidden');
            });

            const response = await this.apiClient.exportPDF(this.checklist.session_id);
            
            if (response.success) {
                // Trigger download
                const downloadUrl = this.apiClient.getPDFDownloadUrl(this.checklist.session_id);
                const link = document.createElement('a');
                link.href = downloadUrl;
                link.download = response.filename || 'compliance-checklist.pdf';
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);

                Utils.showNotification('PDF export started successfully!', 'success');
            } else {
                throw new Error(response.message || 'Failed to export PDF');
            }

        } catch (error) {
            console.error('Export error:', error);
            window.complianceApp.showError(error);
        } finally {
            // Hide loading state
            exportBtns.forEach(btn => {
                btn.disabled = false;
                const spinner = btn.querySelector('.spinner');
                if (spinner) spinner.classList.add('hidden');
            });
        }
    }
}

// Add CSS for compliance items
const complianceStyles = `
    .compliance-item {
        border: 1px solid var(--border-color);
        border-radius: var(--border-radius);
        margin-bottom: 1rem;
        transition: var(--transition);
    }

    .compliance-item:hover {
        border-color: var(--border-hover);
        box-shadow: var(--shadow);
    }

    .compliance-item.completed {
        background-color: var(--success-light);
        border-color: var(--success-color);
    }

    .compliance-item.critical {
        border-left: 4px solid var(--error-color);
    }

    .item-header {
        padding: 1rem;
        border-bottom: 1px solid var(--border-color);
    }

    .checkbox-label {
        display: flex;
        align-items: flex-start;
        cursor: pointer;
        gap: 0.75rem;
    }

    .item-checkbox {
        margin: 0;
    }

    .item-title {
        font-weight: 500;
        line-height: 1.4;
    }

    .item-content {
        padding: 1rem;
    }

    .item-description {
        color: var(--text-secondary);
        margin-bottom: 0.75rem;
        line-height: 1.5;
    }

    .item-details {
        background-color: var(--surface-hover);
        padding: 0.75rem;
        border-radius: var(--border-radius);
        font-size: 0.875rem;
    }

    .detail-item {
        margin-bottom: 0.25rem;
    }

    .detail-item:last-child {
        margin-bottom: 0;
    }

    .badge {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        font-size: 0.75rem;
        font-weight: 500;
        border-radius: 9999px;
        margin-left: 0.5rem;
    }

    .badge-error {
        background-color: var(--error-light);
        color: var(--error-color);
    }

    .text-2xl {
        font-size: 1.5rem;
    }
`;

// Add styles to document
if (!document.getElementById('compliance-dashboard-styles')) {
    const style = document.createElement('style');
    style.id = 'compliance-dashboard-styles';
    style.textContent = complianceStyles;
    document.head.appendChild(style);
}

window.ComplianceDashboard = ComplianceDashboard;