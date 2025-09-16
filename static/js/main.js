// Collect Me IoT - Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Mobile sidebar toggle
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.main-sidebar');
    
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('show');
        });
    }

    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', function(e) {
        if (window.innerWidth <= 768) {
            if (!sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
                sidebar.classList.remove('show');
            }
        }
    });

    // Auto-refresh data every 30 seconds
    setInterval(function() {
        refreshDashboardData();
    }, 30000);

    // Initialize charts if present
    initializeCharts();
});

// Refresh dashboard data
function refreshDashboardData() {
    // Only refresh if on dashboard page
    if (window.location.pathname === '/dashboard' || window.location.pathname === '/') {
        fetch('/api/dashboard-stats')
            .then(response => response.json())
            .then(data => {
                updateStatsCards(data);
            })
            .catch(error => {
                console.error('Error refreshing dashboard data:', error);
            });
    }
}

// Update statistics cards
function updateStatsCards(data) {
    const statsElements = {
        'total-bins': data.total_bins,
        'full-bins': data.full_bins,
        'active-bins': data.active_bins,
        'active-drivers': data.active_drivers
    };

    Object.keys(statsElements).forEach(key => {
        const element = document.getElementById(key);
        if (element) {
            element.textContent = statsElements[key];
        }
    });
}

// Initialize charts
function initializeCharts() {
    // Collection trend chart
    const collectionTrendCtx = document.getElementById('collectionTrendChart');
    if (collectionTrendCtx) {
        new Chart(collectionTrendCtx, {
            type: 'line',
            data: {
                labels: ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'],
                datasets: [{
                    label: 'عدد الحاويات المجمعة',
                    data: [12, 19, 3, 5, 2, 3, 8],
                    borderColor: '#3498db',
                    backgroundColor: 'rgba(52, 152, 219, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Route efficiency chart
    const routeEfficiencyCtx = document.getElementById('routeEfficiencyChart');
    if (routeEfficiencyCtx) {
        new Chart(routeEfficiencyCtx, {
            type: 'bar',
            data: {
                labels: ['المسار 1', 'المسار 2', 'المسار 3', 'المسار 4', 'المسار 5'],
                datasets: [{
                    label: 'كفاءة المسار (%)',
                    data: [85, 92, 78, 88, 95],
                    backgroundColor: [
                        'rgba(52, 152, 219, 0.8)',
                        'rgba(39, 174, 96, 0.8)',
                        'rgba(243, 156, 18, 0.8)',
                        'rgba(231, 76, 60, 0.8)',
                        'rgba(155, 89, 182, 0.8)'
                    ],
                    borderColor: [
                        '#3498db',
                        '#27ae60',
                        '#f39c12',
                        '#e74c3c',
                        '#9b59b6'
                    ],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });
    }
}

// Bin management functions
function createTask(binIds) {
    if (!binIds || binIds.length === 0) {
        alert('يرجى اختيار حاوية واحدة على الأقل');
        return;
    }

    // Open task creation modal or redirect to task creation page
    window.location.href = `/create-task?bins=${binIds.join(',')}`;
}

function assignDriver(binId) {
    // Show driver assignment modal
    const modal = new bootstrap.Modal(document.getElementById('assignDriverModal'));
    modal.show();
    
    // Store selected bin ID
    document.getElementById('selectedBinId').value = binId;
}

function updateBinStatus(binId, status) {
    fetch(`/api/bins/${binId}/status`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status: status })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        } else {
            alert('حدث خطأ في تحديث حالة الحاوية');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('حدث خطأ في تحديث حالة الحاوية');
    });
}

// Driver functions
function startTask(taskId) {
    fetch(`/api/tasks/${taskId}/start`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        } else {
            alert('حدث خطأ في بدء المهمة');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('حدث خطأ في بدء المهمة');
    });
}

function markBinCollected(taskId, binId) {
    fetch(`/api/tasks/${taskId}/bins/${binId}/collected`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        } else {
            alert('حدث خطأ في تسجيل جمع الحاوية');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('حدث خطأ في تسجيل جمع الحاوية');
    });
}

function completeTask(taskId) {
    if (confirm('هل أنت متأكد من إنهاء المهمة؟')) {
        fetch(`/api/tasks/${taskId}/complete`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                location.reload();
            } else {
                alert('حدث خطأ في إنهاء المهمة');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('حدث خطأ في إنهاء المهمة');
        });
    }
}

// Map functions
function initializeMap() {
    // Initialize map with bins and drivers
    const mapContainer = document.getElementById('map');
    if (mapContainer) {
        // This would integrate with a mapping service like Google Maps or Leaflet
        console.log('Initializing map...');
    }
}

function showBinOnMap(binId) {
    // Center map on specific bin
    console.log('Showing bin on map:', binId);
}

function showRouteOnMap(routeId) {
    // Display route on map
    console.log('Showing route on map:', routeId);
}

// Utility functions
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('ar-SA', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString('ar-SA', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

function getFillLevelClass(fillLevel) {
    if (fillLevel >= 80) return 'high';
    if (fillLevel >= 40) return 'medium';
    return 'low';
}

function getStatusBadgeClass(status) {
    switch (status) {
        case 'full': return 'full';
        case 'half': return 'half';
        case 'empty': return 'empty';
        case 'online': return 'online';
        case 'offline': return 'offline';
        case 'busy': return 'busy';
        default: return 'empty';
    }
}

// Export functions for global access
window.CollectMeIoT = {
    createTask,
    assignDriver,
    updateBinStatus,
    startTask,
    markBinCollected,
    completeTask,
    initializeMap,
    showBinOnMap,
    showRouteOnMap,
    formatDate,
    formatTime,
    getFillLevelClass,
    getStatusBadgeClass
};
