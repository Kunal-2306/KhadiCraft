from django.urls import path
from .views import (
    # Dashboard
    AdminDashboardView,
    # Products
    AdminProductListView, AdminProductDetailView,
    AdminProductImagesView, AdminProductVariantsView, AdminProductVariantDetailView,
    AdminProductStockView, AdminProductToggleView, AdminProductFeaturedView, AdminProductBulkView,
    # Categories
    AdminCategoryListView, AdminCategoryDetailView, AdminCategoryToggleView,
    # Fabric Types
    AdminFabricTypeListView, AdminFabricTypeDetailView,
    # Orders
    AdminOrderListView, AdminOrderDetailView,
    AdminOrderStatusView, AdminOrderPaymentStatusView, AdminOrderTrackingView, AdminOrderNoteView,
    AdminOrderInvoiceView,
    # Custom Orders
    AdminCustomOrderListView, AdminCustomOrderDetailView,
    AdminCustomOrderStatusView, AdminCustomOrderAssignView,
    AdminCustomOrderPriceView, AdminCustomOrderNoteView, AdminCustomOrderStagesView,
    # Appointments
    AdminAppointmentListView, AdminAppointmentDetailView,
    AdminAppointmentStatusView, AdminAppointmentAssignView,
    AdminAppointmentNoteView, AdminAppointmentCalendarView,
    # Time Slots
    AdminTimeSlotListView, AdminTimeSlotDetailView,
    # Users
    AdminUserListView, AdminUserDetailView, AdminUserToggleView, AdminUserRoleView,
    AdminTailorListView, AdminStaffListView,
    # Inventory
    AdminInventoryListView, AdminInventoryLowStockView,
    AdminInventoryAdjustView, AdminInventoryLogsView, AdminInventoryProductLogsView,
    # Wholesale
    AdminWholesaleBuyersView, AdminWholesaleBuyerStatusView, AdminWholesaleBuyerDiscountView,
    AdminWholesaleQuotesView, AdminWholesaleQuoteDetailView,
    # Reviews
    AdminReviewListView, AdminReviewApproveView, AdminReviewReplyView, AdminReviewDeleteView,
    # Banners
    AdminBannerListView, AdminBannerDetailView, AdminBannerToggleView,
    # Settings
    AdminSettingsListView, AdminSettingsUpdateView, AdminSettingsUploadView,
    # Reports
    AdminReportSalesView, AdminReportOrdersView, AdminReportProductsView,
    AdminReportCustomersView, AdminReportInventoryView, AdminReportCustomOrdersView,
    AdminReportTailorView, AdminReportExportView,
)

urlpatterns = [
    # Dashboard
    path('dashboard', AdminDashboardView.as_view(), name='admin-dashboard'),

    # Products
    path('products', AdminProductListView.as_view(), name='admin-product-list'),
    path('products/bulk', AdminProductBulkView.as_view(), name='admin-product-bulk'),
    path('products/bulk-action', AdminProductBulkView.as_view(), name='admin-product-bulk-action'),
    path('products/<int:pk>', AdminProductDetailView.as_view(), name='admin-product-detail'),
    path('products/<int:pk>/images', AdminProductImagesView.as_view(), name='admin-product-images'),
    path('products/<int:pk>/images/<int:img_id>', AdminProductImagesView.as_view(), name='admin-product-image-delete'),
    path('products/<int:pk>/variants', AdminProductVariantsView.as_view(), name='admin-product-variants'),
    path('products/<int:pk>/variants/<int:vid>', AdminProductVariantDetailView.as_view(), name='admin-product-variant-detail'),
    path('products/<int:pk>/stock', AdminProductStockView.as_view(), name='admin-product-stock'),
    path('products/<int:pk>/toggle', AdminProductToggleView.as_view(), name='admin-product-toggle'),
    path('products/<int:pk>/featured', AdminProductFeaturedView.as_view(), name='admin-product-featured'),

    # Categories
    path('categories', AdminCategoryListView.as_view(), name='admin-category-list'),
    path('categories/<int:pk>', AdminCategoryDetailView.as_view(), name='admin-category-detail'),
    path('categories/<int:pk>/toggle', AdminCategoryToggleView.as_view(), name='admin-category-toggle'),

    # Fabric Types
    path('fabric-types', AdminFabricTypeListView.as_view(), name='admin-fabric-type-list'),
    path('fabric-types/<int:pk>', AdminFabricTypeDetailView.as_view(), name='admin-fabric-type-detail'),

    # Orders
    path('orders', AdminOrderListView.as_view(), name='admin-order-list'),
    path('orders/<int:pk>', AdminOrderDetailView.as_view(), name='admin-order-detail'),
    path('orders/<int:pk>/status', AdminOrderStatusView.as_view(), name='admin-order-status'),
    path('orders/<int:pk>/payment-status', AdminOrderPaymentStatusView.as_view(), name='admin-order-payment'),
    path('orders/<int:pk>/tracking', AdminOrderTrackingView.as_view(), name='admin-order-tracking'),
    path('orders/<int:pk>/notes', AdminOrderNoteView.as_view(), name='admin-order-notes'),
    path('orders/<int:pk>/invoice', AdminOrderInvoiceView.as_view(), name='admin-order-invoice'),

    # Custom Orders
    path('custom-orders', AdminCustomOrderListView.as_view(), name='admin-custom-order-list'),
    path('custom-orders/<int:pk>', AdminCustomOrderDetailView.as_view(), name='admin-custom-order-detail'),
    path('custom-orders/<int:pk>/status', AdminCustomOrderStatusView.as_view(), name='admin-custom-order-status'),
    path('custom-orders/<int:pk>/assign', AdminCustomOrderAssignView.as_view(), name='admin-custom-order-assign'),
    path('custom-orders/<int:pk>/price', AdminCustomOrderPriceView.as_view(), name='admin-custom-order-price'),
    path('custom-orders/<int:pk>/notes', AdminCustomOrderNoteView.as_view(), name='admin-custom-order-notes'),
    path('custom-orders/<int:pk>/stages', AdminCustomOrderStagesView.as_view(), name='admin-custom-order-stages'),

    # Appointments
    path('appointments', AdminAppointmentListView.as_view(), name='admin-appointment-list'),
    path('appointments/calendar', AdminAppointmentCalendarView.as_view(), name='admin-appointment-calendar'),
    path('appointments/<int:pk>', AdminAppointmentDetailView.as_view(), name='admin-appointment-detail'),
    path('appointments/<int:pk>/status', AdminAppointmentStatusView.as_view(), name='admin-appointment-status'),
    path('appointments/<int:pk>/assign', AdminAppointmentAssignView.as_view(), name='admin-appointment-assign'),
    path('appointments/<int:pk>/notes', AdminAppointmentNoteView.as_view(), name='admin-appointment-notes'),

    # Time Slots
    path('time-slots', AdminTimeSlotListView.as_view(), name='admin-time-slot-list'),
    path('time-slots/<int:pk>', AdminTimeSlotDetailView.as_view(), name='admin-time-slot-detail'),

    # Users
    path('users', AdminUserListView.as_view(), name='admin-user-list'),
    path('users/<int:pk>', AdminUserDetailView.as_view(), name='admin-user-detail'),
    path('users/<int:pk>/toggle', AdminUserToggleView.as_view(), name='admin-user-toggle'),
    path('users/<int:pk>/role', AdminUserRoleView.as_view(), name='admin-user-role'),
    path('tailors', AdminTailorListView.as_view(), name='admin-tailors'),
    path('staff', AdminStaffListView.as_view(), name='admin-staff'),

    # Inventory
    path('inventory', AdminInventoryListView.as_view(), name='admin-inventory'),
    path('inventory/low-stock', AdminInventoryLowStockView.as_view(), name='admin-inventory-low'),
    path('inventory/adjust', AdminInventoryAdjustView.as_view(), name='admin-inventory-adjust'),
    path('inventory/logs', AdminInventoryLogsView.as_view(), name='admin-inventory-logs'),
    path('inventory/<int:product_id>/logs', AdminInventoryProductLogsView.as_view(), name='admin-inventory-product-logs'),

    # Wholesale
    path('wholesale/buyers', AdminWholesaleBuyersView.as_view(), name='admin-wholesale-buyers'),
    path('wholesale/buyers/<int:pk>/status', AdminWholesaleBuyerStatusView.as_view(), name='admin-wholesale-buyer-status'),
    path('wholesale/buyers/<int:pk>/discount', AdminWholesaleBuyerDiscountView.as_view(), name='admin-wholesale-buyer-discount'),
    path('wholesale/quotes', AdminWholesaleQuotesView.as_view(), name='admin-wholesale-quotes'),
    path('wholesale/quotes/<int:pk>', AdminWholesaleQuoteDetailView.as_view(), name='admin-wholesale-quote-detail'),

    # Reviews
    path('reviews', AdminReviewListView.as_view(), name='admin-review-list'),
    path('reviews/<int:pk>/approve', AdminReviewApproveView.as_view(), name='admin-review-approve'),
    path('reviews/<int:pk>/reply', AdminReviewReplyView.as_view(), name='admin-review-reply'),
    path('reviews/<int:pk>', AdminReviewDeleteView.as_view(), name='admin-review-delete'),

    # Banners
    path('banners', AdminBannerListView.as_view(), name='admin-banner-list'),
    path('banners/<int:pk>', AdminBannerDetailView.as_view(), name='admin-banner-detail'),
    path('banners/<int:pk>/toggle', AdminBannerToggleView.as_view(), name='admin-banner-toggle'),

    # Settings
    path('settings', AdminSettingsListView.as_view(), name='admin-settings-list'),
    path('settings/update', AdminSettingsUpdateView.as_view(), name='admin-settings-update'),
    path('settings/upload', AdminSettingsUploadView.as_view(), name='admin-settings-upload'),

    # Reports
    path('reports/sales', AdminReportSalesView.as_view(), name='admin-report-sales'),
    path('reports/orders', AdminReportOrdersView.as_view(), name='admin-report-orders'),
    path('reports/products', AdminReportProductsView.as_view(), name='admin-report-products'),
    path('reports/customers', AdminReportCustomersView.as_view(), name='admin-report-customers'),
    path('reports/inventory', AdminReportInventoryView.as_view(), name='admin-report-inventory'),
    path('reports/custom-orders', AdminReportCustomOrdersView.as_view(), name='admin-report-custom-orders'),
    path('reports/tailor-performance', AdminReportTailorView.as_view(), name='admin-report-tailors'),
    path('reports/export/<str:report_type>', AdminReportExportView.as_view(), name='admin-report-export'),
]
