
from django.urls import path
from rest_framework_simplejwt.views import ( TokenRefreshView, TokenBlacklistView,)
from .views import CustomTokenObtainPairView
from rest_framework_simplejwt.views import TokenBlacklistView
from .views import UserProfileAPIView, UserProfileAPIView, UserRolesPermissionsAPIView, ProjectStageListAPIView ,ProjectStageDetailAPIView ,ProjectDetailAPIView, ProjectListAPIView , ProgressUpdateAPIView
from .views import TaskListAPIView , TaskCreateAPIView , TaskDetailAPIView,TaskProgressUpdateAPIView ,DocumentListAPIView ,DocumentDetailAPIView,DocumentUploadAPIView
from .views import DocumentDownloadAPIView, ProjectMessageListAPIView,MessageDetailAPIView,MessageDeleteAPIView, MessageAttachmentDownloadAPIView
from .views import MediaListAPIView ,MediaDetailAPIView, MediaUploadAPIView,MediaUpdateAPIView, MediaDeleteAPIView,MediaDownloadAPIView,IssueDetailAPIView
from .views import MessageReadStatusAPIView, ProjectChatAccessListAPIView,GrantProjectChatAccessAPIView,RevokeProjectChatAccessAPIView,IssueListAPIView,IssueCreateAPIView,IssueUpdateAPIView
from .views import IssueDeleteAPIView,IssueStatusUpdateAPIView,IssueHistoryAPIView,ResourceListAPIView,ResourceDetailAPIView,ResourceCreateAPIView
from api.views import ResourceUpdateAPIView
from api.views import ResourceDeleteAPIView
from api.views import ResourceTransactionCreateAPIView
from api.views import ResourceTransactionHistoryAPIView
from api.views import ResourceTransactionUpdateAPIView,ResourceTransactionDeleteAPIView
from .views import (
    InvoiceListAPIView,InvoiceCreateAPIView,InvoiceDetailAPIView,InvoiceItemListCreateAPIView,InvoiceItemDetailAPIView,ProjectAssignmentListCreateAPIView,ProjectAssignmentDetailAPIView,
    PaymentListAPIView,PaymentCreateAPIView,PaymentDetailAPIView,PaymentHistoryAPIView, ProjectBillingSummaryAPIView,FinancialReportsAPIView, InvoicePDFAPIView,
    NotificationListAPIView,NotificationDetailAPIView,NotificationMarkReadAPIView,NotificationMarkAllReadAPIView,NotificationUnreadCountAPIView,DailySiteReportListCreateAPIView,DailySiteReportDetailAPIView,
)
from .views import UserListCreateAPIView, UserDetailAPIView
from .views import ClientListCreateAPIView,ClientDetailAPIView,ClientAccessAPIView
from .views import ClientCreateAccountAPIView
from .views import ( ProjectTransferAPIView, ProjectRemoveAccessAPIView,)
from .views import ( ProjectTransferAPIView, ProjectRemoveAccessAPIView,ActivityHistoryAPIView)
from .views import DashboardAPIView
from .views import (
    ClientPasswordResetRequestAPIView,
    ClientPasswordResetConfirmAPIView,ClientProfilePhotoAPIView
)

app_name = 'api'

urlpatterns = [
    path('token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/blacklist/', TokenBlacklistView.as_view(), name='token_blacklist'),
    path('profile/', UserProfileAPIView.as_view(), name='user_profile'),
    path( 'roles-permissions/',UserRolesPermissionsAPIView.as_view(), name='roles_permissions',),
    path('projects/', ProjectListAPIView.as_view(), name='project_list'),
    path( 'projects/<int:pk>/', ProjectDetailAPIView.as_view(), name='project_detail'),
    path( 'stages/', ProjectStageListAPIView.as_view(), name='project-stage-list'),
    path('stages/<int:pk>/', ProjectStageDetailAPIView.as_view(),name='project-stage-detail'),
    path( 'stages/<int:pk>/progress/', ProgressUpdateAPIView.as_view(), name='stage-progress-update'),
    path( 'tasks/', TaskListAPIView.as_view(), name='task-list'),
    path( 'projects/<int:pk>/tasks/', TaskCreateAPIView.as_view(),name='task-create'),
    path( 'tasks/<int:pk>/', TaskDetailAPIView.as_view(), name='task-detail'),
    path( 'tasks/<int:pk>/progress/',TaskProgressUpdateAPIView.as_view(), name='task-progress-update'),
    path(  'documents/', DocumentListAPIView.as_view(), name='document-list'),
    path('documents/<int:pk>/', DocumentDetailAPIView.as_view(), name='document-detail'),
    path( 'projects/<int:project_id>/documents/', DocumentUploadAPIView.as_view(), name='document-upload'),
    path( 'documents/<int:pk>/download/', DocumentDownloadAPIView.as_view(), name='document-download'),
    path('media/',MediaListAPIView.as_view(),name='media-list'),
    path('media/<int:pk>/', MediaDetailAPIView.as_view(), name='media-detail'),
    path( 'projects/<int:project_id>/media/upload/', MediaUploadAPIView.as_view(), name='media-upload'),
    path( 'media/<int:pk>/update/', MediaUpdateAPIView.as_view(),name='media-update'),
    path( 'media/<int:pk>/delete/',MediaDeleteAPIView.as_view(),name='media-delete'),
    path( 'media/<int:pk>/download/', MediaDownloadAPIView.as_view(), name='media-download'),
    path( 'projects/<int:project_id>/messages/', ProjectMessageListAPIView.as_view(), name='project-message-list'),
    path('messages/<int:message_id>/', MessageDetailAPIView.as_view(), name='message-detail'),
    path( 'messages/<int:message_id>/delete/', MessageDeleteAPIView.as_view(), name='message-delete'),
    path('messages/<int:message_id>/download/', MessageAttachmentDownloadAPIView.as_view(),name='message-attachment-download'),
    path('messages/<int:message_id>/read-status/', MessageReadStatusAPIView.as_view(), name='message-read-status'),
    path( 'projects/<int:project_id>/chat-access/', ProjectChatAccessListAPIView.as_view(), name='project-chat-access-list'),
    path(  'projects/<int:project_id>/chat-access/grant/', GrantProjectChatAccessAPIView.as_view(),name='grant-project-chat-access'),
    path( 'projects/<int:project_id>/chat-access/<int:user_id>/revoke/', RevokeProjectChatAccessAPIView.as_view(),name='revoke-project-chat-access'),
    path( 'issues/',IssueListAPIView.as_view(), name='issue-list'),
    path( 'projects/<int:project_id>/issues/', IssueCreateAPIView.as_view(), name='issue-create'),
    path( 'issues/<int:issue_id>/', IssueDetailAPIView.as_view(), name='issue-detail'),
    path( 'issues/<int:issue_id>/update/', IssueUpdateAPIView.as_view(), name='issue-update'),
    path( 'issues/<int:issue_id>/delete/',  IssueDeleteAPIView.as_view(),name='issue-delete'),
    path('issues/<int:issue_id>/status/', IssueStatusUpdateAPIView.as_view(), name='issue-status-update'),
    path( 'issues/<int:issue_id>/history/', IssueHistoryAPIView.as_view(), name='issue-history'),
    path('resources/', ResourceListAPIView.as_view(), name='resource-list'),
    path( 'resources/<int:resource_id>/', ResourceDetailAPIView.as_view(),name='resource-detail'),
    path( 'projects/<int:project_id>/resources/',ResourceCreateAPIView.as_view(),name='resource-create'),
    path( 'resources/<int:resource_id>/update/', ResourceUpdateAPIView.as_view(),name='resource-update'),
    path( 'resources/<int:resource_id>/delete/',ResourceDeleteAPIView.as_view(),name='resource-delete'),
    path('resources/<int:resource_id>/transactions/', ResourceTransactionCreateAPIView.as_view(), name='resource-transaction-create'),
    path('resources/<int:resource_id>/transactions/history/',ResourceTransactionHistoryAPIView.as_view(), name='resource-transaction-history'),
    path( 'resource-transactions/<int:transaction_id>/update/', ResourceTransactionUpdateAPIView.as_view(), name='resource-transaction-update'),
    path( 'resource-transactions/<int:transaction_id>/delete/', ResourceTransactionDeleteAPIView.as_view(), name='resource-transaction-delete'),
    path('invoices/', InvoiceListAPIView.as_view(), name='invoice-list'),
    path('projects/<int:project_id>/invoices/', InvoiceCreateAPIView.as_view(), name='invoice-create'),
    path( 'invoices/<int:invoice_id>/', InvoiceDetailAPIView.as_view(), name='invoice-detail'),
    path('invoices/<int:invoice_id>/items/', InvoiceItemListCreateAPIView.as_view(), name='invoice-item-list-create'),
    path( 'invoice-items/<int:item_id>/', InvoiceItemDetailAPIView.as_view(), name='invoice-item-detail'),
    path('payments/', PaymentListAPIView.as_view(), name='payment-list'),
    path( 'invoices/<int:invoice_id>/payments/', PaymentCreateAPIView.as_view(), name='payment-create'),
    path('payments/<int:payment_id>/', PaymentDetailAPIView.as_view(), name='payment-detail' ),
    path( 'invoices/<int:invoice_id>/payments/history/', PaymentHistoryAPIView.as_view(),name='payment-history'),
    path('projects/<int:project_id>/billing/summary/', ProjectBillingSummaryAPIView.as_view(), name='project-billing-summary'),
    path( 'financial-reports/', FinancialReportsAPIView.as_view(), name='financial-reports' ),
    path( 'invoices/<int:invoice_id>/pdf/', InvoicePDFAPIView.as_view(), name='invoice-pdf'),
    path('notifications/', NotificationListAPIView.as_view(), name='notification-list'),
    path('notifications/mark-all-read/', NotificationMarkAllReadAPIView.as_view(), name='notification-mark-all-read'),
    path('notifications/unread-count/', NotificationUnreadCountAPIView.as_view(), name='notification-unread-count'),
    path('notifications/<int:pk>/', NotificationDetailAPIView.as_view(), name='notification-detail'),
    path('notifications/<int:pk>/read/', NotificationMarkReadAPIView.as_view(), name='notification-mark-read'),
    path(  'daily-reports/', DailySiteReportListCreateAPIView.as_view(),name='daily-report-list-create'),
    path( 'daily-reports/<int:pk>/', DailySiteReportDetailAPIView.as_view(), name='daily-report-detail'),
    path('assignments/', ProjectAssignmentListCreateAPIView.as_view(),name='assignment-list-create'),
    path( 'assignments/<int:pk>/', ProjectAssignmentDetailAPIView.as_view(),name='assignment-detail'),
    path('users/', UserListCreateAPIView.as_view(), name='user-list-create'),
    path('users/<int:pk>/', UserDetailAPIView.as_view(), name='user-detail'),
    path( 'clients/', ClientListCreateAPIView.as_view(), name='client-list-create'),
    path( 'clients/<int:pk>/', ClientDetailAPIView.as_view(),name='client-detail'),
    path('clients/<int:pk>/access/',ClientAccessAPIView.as_view(),name='client-access'),
    path( 'clients/create-account/', ClientCreateAccountAPIView.as_view(), name='client-create-account'),
    path( 'clients/<int:client_id>/projects/<int:project_id>/transfer/', ProjectTransferAPIView.as_view(), name='client-project-transfer-api'),
    path( 'clients/<int:client_id>/projects/<int:project_id>/remove-access/', ProjectRemoveAccessAPIView.as_view(), name='client-project-remove-access-api'),
    path('activity/', ActivityHistoryAPIView.as_view(), name='activity-history'),
    path('dashboard/', DashboardAPIView.as_view(), name='dashboard'),
    path('auth/password-reset/', ClientPasswordResetRequestAPIView.as_view(),name='password-reset-request'),
    path( 'auth/password-reset/confirm/', ClientPasswordResetConfirmAPIView.as_view(), name='password-reset-confirm'),
    path( 'client/profile-photo/', ClientProfilePhotoAPIView.as_view(), name='client-profile-photo'),

]
