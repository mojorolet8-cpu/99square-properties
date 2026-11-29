import csv
from decimal import Decimal
from datetime import timedelta
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import slugify

from properties.models import Property, Project, PropertyImage
from enquiries.models import Enquiry, Buyer, Seller, FollowUp
from subscribers.models import EmailSubscriber, EmailCampaign
from chatbot.models import FAQ
from blog.models import BlogPost
from dashboard.models import AuditLog
from services.email_service import EmailAutomationService

from django.contrib.auth import logout

def dashboard_logout(request):
    """
    User-friendly sign out endpoint that supports both GET and POST.
    Clears the session and redirects to admin login.
    """
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('/admin/login/?next=/dashboard/')

def is_staff_check(user):
    return user.is_authenticated and user.is_staff


# ==========================================
# 1. DASHBOARD OVERVIEW & ANALYTICS
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_home(request):
    """
    Property Manager Dashboard Overview (Screen 11).
    Displays core real estate KPIs, 14-day enquiry trend, and recent pipeline activity.
    """
    total_properties = Property.objects.count()
    active_properties = Property.objects.filter(status='available').count()
    total_projects = Project.objects.count()
    new_enquiries_count = Enquiry.objects.filter(status='new').count()
    total_subscribers = EmailSubscriber.objects.count()
    active_subscribers = EmailSubscriber.objects.filter(status='active').count()
    total_campaigns = EmailCampaign.objects.count()
    total_posts = BlogPost.objects.count()

    recent_enquiries = Enquiry.objects.all().select_related('buyer', 'seller', 'property')[:8]
    recent_actions = AuditLog.objects.all().select_related('admin_user')[:6]

    # Generate 14-day chart trend data
    today = timezone.now().date()
    days = []
    enquiry_counts = []
    for i in range(13, -1, -1):
        day = today - timedelta(days=i)
        count = Enquiry.objects.filter(created_at__date=day).count()
        days.append(day.strftime('%b %d'))
        enquiry_counts.append(count)

    context = {
        'total_properties': total_properties,
        'active_properties': active_properties,
        'total_projects': total_projects,
        'new_enquiries_count': new_enquiries_count,
        'total_subscribers': total_subscribers,
        'active_subscribers': active_subscribers,
        'total_campaigns': total_campaigns,
        'total_posts': total_posts,
        'recent_enquiries': recent_enquiries,
        'recent_actions': recent_actions,
        'chart_labels': days,
        'chart_values': enquiry_counts,
        'chart_max': max(enquiry_counts) + 5 if enquiry_counts else 10,
    }
    return render(request, 'dashboard/index.html', context)


# ==========================================
# 2. PROPERTY LISTINGS & FULL CRUD + BULK
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_properties(request):
    """
    Properties Management: Search, Facet Filters, Bulk Actions (Delete, Status, CSV Export).
    """
    if request.method == 'POST':
        action = request.POST.get('bulk_action')
        selected_ids = request.POST.getlist('selected_properties')

        if not selected_ids:
            messages.warning(request, "No properties were selected for the bulk action.")
            return redirect('dashboard_properties')

        selected_props = Property.objects.filter(id__in=selected_ids)
        count = selected_props.count()

        if action == 'bulk_delete':
            titles = list(selected_props.values_list('title', flat=True)[:5])
            selected_props.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Bulk Deleted {count} Properties",
                entity_type="Property",
                entity_id=f"{count} items",
                details=f"Deleted {count} properties: {', '.join(titles)}"
            )
            messages.success(request, f"Successfully deleted {count} selected properties.")
            return redirect('dashboard_properties')

        elif action == 'bulk_available':
            selected_props.update(status='available')
            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Bulk Published {count} Properties",
                entity_type="Property",
                entity_id=f"{count} items",
                details=f"Marked {count} properties as Available"
            )
            messages.success(request, f"Marked {count} properties as Available / Published.")
            return redirect('dashboard_properties')

        elif action == 'bulk_on_hold':
            selected_props.update(status='on_hold')
            messages.success(request, f"Marked {count} properties as On Hold.")
            return redirect('dashboard_properties')

        elif action == 'bulk_sold':
            selected_props.update(status='sold')
            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Bulk Sold {count} Properties",
                entity_type="Property",
                entity_id=f"{count} items",
                details=f"Marked {count} properties as Sold"
            )
            messages.success(request, f"Marked {count} properties as Sold.")
            return redirect('dashboard_properties')

        elif action == 'bulk_export':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="99square_properties_export.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', 'Title', 'Location', 'Locality', 'Area', 'Unit', 'Price (INR)', 'Status', 'Approval', 'RERA No'])
            for p in selected_props:
                writer.writerow([str(p.id), p.title, p.location, p.locality, str(p.area), p.area_unit, str(p.price_inr), p.status, p.approval_status, p.rera_number])
            return response

    # Filters & Search
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    locality_filter = request.GET.get('locality', '').strip()
    type_filter = request.GET.get('type', '').strip()

    qs = Property.objects.all().select_related('project')
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(location__icontains=q) | Q(locality__icontains=q) | Q(rera_number__icontains=q))
    if status_filter:
        qs = qs.filter(status=status_filter)
    if locality_filter:
        qs = qs.filter(locality__iexact=locality_filter)
    if type_filter:
        qs = qs.filter(property_type=type_filter)

    localities = Property.objects.values_list('locality', flat=True).distinct()

    context = {
        'properties': qs,
        'q': q,
        'current_status': status_filter,
        'current_locality': locality_filter,
        'current_type': type_filter,
        'localities': localities,
        'status_choices': Property.STATUS_CHOICES,
        'type_choices': Property.TYPE_CHOICES,
    }
    return render(request, 'dashboard/properties.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_property_create(request):
    """
    Create a new property listing with complete land specifications and legal clearance.
    """
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        project_id = request.POST.get('project')
        location = request.POST.get('location', '').strip()
        locality = request.POST.get('locality', 'Manipal').strip()
        district = request.POST.get('district', 'Udupi').strip()
        area = request.POST.get('area', '5.00').strip()
        area_unit = request.POST.get('area_unit', 'cents')
        price = request.POST.get('price_inr', '3000000').strip()
        property_type = request.POST.get('property_type', 'residential')
        facing = request.POST.get('facing', 'East')
        road_width = request.POST.get('road_width', '30 ft Tar Road').strip()
        description = request.POST.get('description', '').strip()
        status = request.POST.get('status', 'draft')
        cover_image_url = request.POST.get('cover_image_url', '').strip()
        approval_status = request.POST.get('approval_status', 'DTCP Approved, 100% Clear Title').strip()
        rera_number = request.POST.get('rera_number', '').strip()
        clear_title_evidence = request.POST.get('clear_title_evidence', 'Verified 30-year Encumbrance Certificate & Bhoomi RTC').strip()
        featured = request.POST.get('featured') == 'on'

        project_obj = None
        if project_id:
            project_obj = Project.objects.filter(id=project_id).first()

        prop = Property.objects.create(
            title=title,
            project=project_obj,
            location=location,
            locality=locality,
            district=district,
            area=Decimal(area),
            area_unit=area_unit,
            price_inr=Decimal(price),
            property_type=property_type,
            facing=facing,
            road_width=road_width,
            description=description,
            status=status,
            cover_image_url=cover_image_url or 'https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=800&q=80',
            approval_status=approval_status,
            rera_number=rera_number,
            clear_title_evidence=clear_title_evidence,
            featured=featured,
        )

        AuditLog.objects.create(
            admin_user=request.user,
            action="Property Created",
            entity_type="Property",
            entity_id=str(prop.id),
            details=f"Created property '{prop.title}' in {prop.location}"
        )

        messages.success(request, f"Property '{prop.title}' created successfully!")
        return redirect('dashboard_properties')

    projects = Project.objects.all()
    context = {
        'projects': projects,
        'status_choices': Property.STATUS_CHOICES,
        'type_choices': Property.TYPE_CHOICES,
        'facing_choices': Property.FACING_CHOICES,
        'area_unit_choices': Property.AREA_UNIT_CHOICES,
    }
    return render(request, 'dashboard/property_form.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_property_edit(request, prop_id):
    """
    Edit existing property listing: all legal and physical specifications.
    """
    prop = get_object_or_404(Property, id=prop_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            prop_title = prop.title
            prop.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action="Property Deleted",
                entity_type="Property",
                entity_id=str(prop_id),
                details=f"Deleted property '{prop_title}' from edit form"
            )
            messages.success(request, f"Listing '{prop_title}' permanently deleted.")
            return redirect('dashboard_properties')

        # Update fields
        prop.title = request.POST.get('title', prop.title).strip()
        project_id = request.POST.get('project')
        if project_id:
            prop.project = Project.objects.filter(id=project_id).first()
        else:
            prop.project = None

        prop.location = request.POST.get('location', prop.location).strip()
        prop.locality = request.POST.get('locality', prop.locality).strip()
        prop.district = request.POST.get('district', prop.district).strip()
        
        area_val = request.POST.get('area')
        if area_val:
            prop.area = Decimal(area_val)
        prop.area_unit = request.POST.get('area_unit', prop.area_unit)

        price_val = request.POST.get('price_inr')
        if price_val:
            prop.price_inr = Decimal(price_val)

        prop.property_type = request.POST.get('property_type', prop.property_type)
        prop.facing = request.POST.get('facing', prop.facing)
        prop.road_width = request.POST.get('road_width', prop.road_width).strip()
        prop.description = request.POST.get('description', prop.description).strip()
        prop.status = request.POST.get('status', prop.status)
        prop.cover_image_url = request.POST.get('cover_image_url', prop.cover_image_url).strip()
        prop.approval_status = request.POST.get('approval_status', prop.approval_status).strip()
        prop.rera_number = request.POST.get('rera_number', prop.rera_number).strip()
        prop.clear_title_evidence = request.POST.get('clear_title_evidence', prop.clear_title_evidence).strip()
        prop.featured = request.POST.get('featured') == 'on'

        prop.save()

        AuditLog.objects.create(
            admin_user=request.user,
            action="Property Updated",
            entity_type="Property",
            entity_id=str(prop.id),
            details=f"Updated property '{prop.title}' (Status: {prop.status})"
        )

        messages.success(request, f"Property '{prop.title}' updated successfully.")
        if request.POST.get('save_and_continue'):
            return redirect('dashboard_property_edit', prop_id=prop.id)
        return redirect('dashboard_properties')

    projects = Project.objects.all()
    context = {
        'prop': prop,
        'projects': projects,
        'status_choices': Property.STATUS_CHOICES,
        'type_choices': Property.TYPE_CHOICES,
        'facing_choices': Property.FACING_CHOICES,
        'area_unit_choices': Property.AREA_UNIT_CHOICES,
    }
    return render(request, 'dashboard/property_edit.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_property_toggle_status(request, prop_id):
    prop = get_object_or_404(Property, id=prop_id)
    new_status = request.POST.get('new_status')
    if new_status in dict(Property.STATUS_CHOICES):
        old_status = prop.status
        prop.status = new_status
        prop.save()

        AuditLog.objects.create(
            admin_user=request.user,
            action=f"Property Status: {old_status} -> {new_status}",
            entity_type="Property",
            entity_id=str(prop.id),
            details=f"Status changed to {new_status}"
        )
        messages.success(request, f"Property status changed to {prop.get_status_display()}.")
    return redirect('dashboard_properties')


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_property_delete(request, prop_id):
    """
    Permanently deletes a property listing from the dashboard and records an audit log.
    """
    if request.method == 'POST':
        prop = get_object_or_404(Property, id=prop_id)
        prop_title = prop.title
        prop.delete()

        AuditLog.objects.create(
            admin_user=request.user,
            action="Property Deleted",
            entity_type="Property",
            entity_id=str(prop_id),
            details=f"Permanently deleted listing '{prop_title}'"
        )
        messages.success(request, f"Listing '{prop_title}' has been successfully deleted.")
    return redirect('dashboard_properties')


# ==========================================
# 3. PROJECT & LAYOUT MANAGEMENT (CRUD)
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_projects(request):
    """
    Layouts & Plotted Developments Management (CRUD + Bulk Actions).
    """
    if request.method == 'POST':
        action = request.POST.get('bulk_action')
        selected_ids = request.POST.getlist('selected_projects')
        if not selected_ids:
            messages.warning(request, "No projects selected.")
            return redirect('dashboard_projects')

        selected_projects = Project.objects.filter(id__in=selected_ids)
        count = selected_projects.count()

        if action == 'bulk_delete':
            names = list(selected_projects.values_list('name', flat=True)[:5])
            selected_projects.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Bulk Deleted {count} Projects",
                entity_type="Project",
                entity_id=f"{count} items",
                details=f"Deleted projects: {', '.join(names)}"
            )
            messages.success(request, f"Deleted {count} selected projects.")
            return redirect('dashboard_projects')

        elif action == 'bulk_export':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="99square_projects_export.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', 'Name', 'Location', 'Status', 'Total Plots', 'Available Plots', 'Approvals'])
            for proj in selected_projects:
                writer.writerow([str(proj.id), proj.name, proj.location, proj.status, proj.total_plots, proj.available_plots, proj.approvals])
            return response

    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = Project.objects.all().annotate(prop_count=Count('properties'))
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(location__icontains=q) | Q(approvals__icontains=q))
    if status_filter:
        qs = qs.filter(status=status_filter)

    context = {
        'projects': qs,
        'q': q,
        'current_status': status_filter,
        'status_choices': Project.STATUS_CHOICES,
    }
    return render(request, 'dashboard/projects.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_project_create(request):
    """
    Create a new plotted layout/project.
    """
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        location = request.POST.get('location', '').strip()
        status = request.POST.get('status', 'ongoing')
        total_plots = int(request.POST.get('total_plots', 30))
        available_plots = int(request.POST.get('available_plots', 15))
        approvals = request.POST.get('approvals', 'DTCP Approved, RERA Registered').strip()
        description = request.POST.get('description', '').strip()
        cover_image_url = request.POST.get('cover_image_url', '').strip()

        proj = Project.objects.create(
            name=name,
            location=location,
            status=status,
            total_plots=total_plots,
            available_plots=available_plots,
            approvals=approvals,
            description=description,
            cover_image_url=cover_image_url or 'https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=800&q=80'
        )

        AuditLog.objects.create(
            admin_user=request.user,
            action="Project Created",
            entity_type="Project",
            entity_id=str(proj.id),
            details=f"Created layout '{proj.name}' in {proj.location}"
        )
        messages.success(request, f"Project '{proj.name}' created successfully!")
        return redirect('dashboard_projects')

    return render(request, 'dashboard/project_form.html', {'status_choices': Project.STATUS_CHOICES})


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_project_edit(request, project_id):
    """
    Edit existing plotted project details.
    """
    proj = get_object_or_404(Project, id=project_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            proj_name = proj.name
            proj.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action="Project Deleted",
                entity_type="Project",
                entity_id=str(project_id),
                details=f"Deleted layout '{proj_name}'"
            )
            messages.success(request, f"Project '{proj_name}' permanently deleted.")
            return redirect('dashboard_projects')

        proj.name = request.POST.get('name', proj.name).strip()
        proj.location = request.POST.get('location', proj.location).strip()
        proj.status = request.POST.get('status', proj.status)
        proj.total_plots = int(request.POST.get('total_plots', proj.total_plots))
        proj.available_plots = int(request.POST.get('available_plots', proj.available_plots))
        proj.approvals = request.POST.get('approvals', proj.approvals).strip()
        proj.description = request.POST.get('description', proj.description).strip()
        proj.cover_image_url = request.POST.get('cover_image_url', proj.cover_image_url).strip()
        proj.save()

        AuditLog.objects.create(
            admin_user=request.user,
            action="Project Updated",
            entity_type="Project",
            entity_id=str(proj.id),
            details=f"Updated layout '{proj.name}'"
        )
        messages.success(request, f"Project '{proj.name}' updated successfully.")
        return redirect('dashboard_projects')

    return render(request, 'dashboard/project_edit.html', {'proj': proj, 'status_choices': Project.STATUS_CHOICES})


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_project_delete(request, project_id):
    if request.method == 'POST':
        proj = get_object_or_404(Project, id=project_id)
        proj_name = proj.name
        proj.delete()
        AuditLog.objects.create(
            admin_user=request.user,
            action="Project Deleted",
            entity_type="Project",
            entity_id=str(project_id),
            details=f"Deleted project '{proj_name}'"
        )
        messages.success(request, f"Project '{proj_name}' deleted.")
    return redirect('dashboard_projects')


# ==========================================
# 4. ENQUIRIES & LEAD PIPELINE (CRM)
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_enquiries(request):
    """
    Enquiries pipeline management with Bulk Actions (Delete, Status Change, CSV Export).
    """
    if request.method == 'POST':
        action = request.POST.get('bulk_action')
        selected_ids = request.POST.getlist('selected_enquiries')

        if not selected_ids:
            messages.warning(request, "No enquiries selected.")
            return redirect('dashboard_enquiries')

        selected_enquiries = Enquiry.objects.filter(id__in=selected_ids)
        count = selected_enquiries.count()

        if action == 'bulk_delete':
            selected_enquiries.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Bulk Deleted {count} Enquiries",
                entity_type="Enquiry",
                entity_id=f"{count} items",
                details=f"Deleted {count} enquiries"
            )
            messages.success(request, f"Deleted {count} selected enquiries.")
            return redirect('dashboard_enquiries')

        elif action in ['bulk_contacted', 'bulk_qualified', 'bulk_site_visit', 'bulk_converted', 'bulk_not_proceeding']:
            target_status = action.replace('bulk_', '')
            selected_enquiries.update(status=target_status)
            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Bulk Status Update to {target_status}",
                entity_type="Enquiry",
                entity_id=f"{count} items",
                details=f"Changed {count} enquiries to {target_status}"
            )
            messages.success(request, f"Updated {count} enquiries to status '{target_status}'.")
            return redirect('dashboard_enquiries')

        elif action == 'bulk_export':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="99square_leads_export.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', 'Type', 'Name', 'Email', 'Phone', 'Location', 'Budget', 'Plot Size', 'Status', 'Date Received'])
            for e in selected_enquiries:
                writer.writerow([str(e.id), e.enquiry_type, e.name, e.email, e.phone, e.location, e.budget, e.plot_size, e.status, e.created_at.strftime('%Y-%m-%d %H:%M')])
            return response

    status_filter = request.GET.get('status')
    type_filter = request.GET.get('type')
    q = request.GET.get('q', '').strip()

    qs = Enquiry.objects.all().select_related('buyer', 'seller', 'property')

    if status_filter:
        qs = qs.filter(status=status_filter)
    if type_filter:
        qs = qs.filter(enquiry_type=type_filter)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(location__icontains=q))

    context = {
        'enquiries': qs,
        'current_status': status_filter,
        'current_type': type_filter,
        'q': q,
        'status_choices': Enquiry.STATUS_CHOICES,
        'type_choices': Enquiry.TYPE_CHOICES,
    }
    return render(request, 'dashboard/enquiries.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_enquiry_detail(request, enquiry_id):
    """
    Detailed enquiry view with status updater, follow-up logging, and delete option.
    """
    enquiry = get_object_or_404(Enquiry, id=enquiry_id)
    follow_ups = enquiry.follow_ups.all()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete_enquiry':
            enq_name = enquiry.name
            enquiry.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action="Enquiry Deleted",
                entity_type="Enquiry",
                entity_id=str(enquiry_id),
                details=f"Deleted enquiry from {enq_name}"
            )
            messages.success(request, f"Enquiry from {enq_name} deleted.")
            return redirect('dashboard_enquiries')

        elif action == 'update_status':
            new_status = request.POST.get('status')
            admin_notes = request.POST.get('admin_notes', '').strip()
            old_status = enquiry.status
            enquiry.status = new_status
            if admin_notes:
                enquiry.admin_notes = admin_notes
            enquiry.save()

            AuditLog.objects.create(
                admin_user=request.user,
                action=f"Enquiry Status Changed: {old_status} -> {new_status}",
                entity_type="Enquiry",
                entity_id=str(enquiry.id),
                details=f"Updated status for {enquiry.name} to {new_status}"
            )
            messages.success(request, f"Enquiry status updated to {enquiry.get_status_display()}.")

        elif action == 'add_follow_up':
            note = request.POST.get('private_note', '').strip()
            due_at = request.POST.get('due_at') or timezone.now()
            if note:
                FollowUp.objects.create(
                    enquiry=enquiry,
                    admin_user=request.user,
                    due_at=due_at,
                    private_note=note
                )
                messages.success(request, "Follow-up note added.")

        return redirect('dashboard_enquiry_detail', enquiry_id=enquiry.id)

    context = {
        'enquiry': enquiry,
        'follow_ups': follow_ups,
        'status_choices': Enquiry.STATUS_CHOICES,
    }
    return render(request, 'dashboard/enquiry_detail.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_enquiry_delete(request, enquiry_id):
    if request.method == 'POST':
        enquiry = get_object_or_404(Enquiry, id=enquiry_id)
        enq_name = enquiry.name
        enquiry.delete()
        AuditLog.objects.create(
            admin_user=request.user,
            action="Enquiry Deleted",
            entity_type="Enquiry",
            entity_id=str(enquiry_id),
            details=f"Deleted enquiry from {enq_name}"
        )
        messages.success(request, f"Enquiry from {enq_name} deleted.")
    return redirect('dashboard_enquiries')


# ==========================================
# 5. BLOG & MARKET INSIGHTS (CRUD)
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_blog(request):
    """
    Blog & Market Insights management with search, filters, and bulk actions.
    """
    if request.method == 'POST':
        action = request.POST.get('bulk_action')
        selected_ids = request.POST.getlist('selected_posts')
        if not selected_ids:
            messages.warning(request, "No blog posts selected.")
            return redirect('dashboard_blog')

        selected_posts = BlogPost.objects.filter(id__in=selected_ids)
        count = selected_posts.count()

        if action == 'bulk_delete':
            selected_posts.delete()
            messages.success(request, f"Deleted {count} blog articles.")
            return redirect('dashboard_blog')
        elif action == 'bulk_publish':
            selected_posts.update(is_published=True)
            messages.success(request, f"Published {count} blog articles.")
            return redirect('dashboard_blog')
        elif action == 'bulk_draft':
            selected_posts.update(is_published=False)
            messages.success(request, f"Converted {count} articles to draft.")
            return redirect('dashboard_blog')

    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = BlogPost.objects.all()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(category__icontains=q) | Q(summary__icontains=q))
    if status_filter == 'published':
        qs = qs.filter(is_published=True)
    elif status_filter == 'draft':
        qs = qs.filter(is_published=False)

    context = {
        'posts': qs,
        'q': q,
        'current_status': status_filter,
    }
    return render(request, 'dashboard/blog.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_blog_create(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        category = request.POST.get('category', 'Buying Guide').strip()
        author = request.POST.get('author', '99Square Research Team').strip()
        read_time = request.POST.get('read_time', '4 min read').strip()
        summary = request.POST.get('summary', '').strip()
        content = request.POST.get('content', '').strip()
        cover_image_url = request.POST.get('cover_image_url', '').strip()
        is_published = request.POST.get('is_published') == 'on'
        published_date_display = request.POST.get('published_date_display', timezone.now().strftime('%b %d, %Y'))

        post = BlogPost.objects.create(
            title=title,
            category=category,
            author=author,
            read_time=read_time,
            summary=summary,
            content=content,
            cover_image_url=cover_image_url or 'https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=800&q=80',
            is_published=is_published,
            published_date_display=published_date_display
        )

        AuditLog.objects.create(
            admin_user=request.user,
            action="Blog Post Created",
            entity_type="BlogPost",
            entity_id=str(post.id),
            details=f"Created article '{post.title}'"
        )
        messages.success(request, f"Article '{post.title}' published successfully.")
        return redirect('dashboard_blog')

    return render(request, 'dashboard/blog_form.html')


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_blog_edit(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            post_title = post.title
            post.delete()
            AuditLog.objects.create(
                admin_user=request.user,
                action="Blog Post Deleted",
                entity_type="BlogPost",
                entity_id=str(post_id),
                details=f"Deleted article '{post_title}'"
            )
            messages.success(request, f"Article '{post_title}' deleted.")
            return redirect('dashboard_blog')

        post.title = request.POST.get('title', post.title).strip()
        post.category = request.POST.get('category', post.category).strip()
        post.author = request.POST.get('author', post.author).strip()
        post.read_time = request.POST.get('read_time', post.read_time).strip()
        post.summary = request.POST.get('summary', post.summary).strip()
        post.content = request.POST.get('content', post.content).strip()
        post.cover_image_url = request.POST.get('cover_image_url', post.cover_image_url).strip()
        post.is_published = request.POST.get('is_published') == 'on'
        post.published_date_display = request.POST.get('published_date_display', post.published_date_display)
        post.save()

        AuditLog.objects.create(
            admin_user=request.user,
            action="Blog Post Updated",
            entity_type="BlogPost",
            entity_id=str(post.id),
            details=f"Updated article '{post.title}'"
        )
        messages.success(request, f"Article '{post.title}' updated.")
        return redirect('dashboard_blog')

    return render(request, 'dashboard/blog_edit.html', {'post': post})


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_blog_delete(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(BlogPost, id=post_id)
        post_title = post.title
        post.delete()
        AuditLog.objects.create(
            admin_user=request.user,
            action="Blog Post Deleted",
            entity_type="BlogPost",
            entity_id=str(post_id),
            details=f"Deleted article '{post_title}'"
        )
        messages.success(request, f"Article '{post_title}' deleted.")
    return redirect('dashboard_blog')


# ==========================================
# 6. SUBSCRIBERS & CAMPAIGNS
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_subscribers(request):
    """
    Subscribers & email campaigns management with Bulk Actions & CSV Export.
    """
    if request.method == 'POST':
        action = request.POST.get('action') or request.POST.get('bulk_action')

        if action == 'broadcast_property':
            prop_id = request.POST.get('property_id')
            prop = get_object_or_404(Property, id=prop_id)
            sent_count = EmailAutomationService.broadcast_property_update(prop)

            AuditLog.objects.create(
                admin_user=request.user,
                action="Campaign Broadcasted",
                entity_type="EmailCampaign",
                entity_id=str(prop.id),
                details=f"Broadcasted '{prop.title}' to {sent_count} active verified subscribers."
            )
            messages.success(request, f"Email campaign successfully queued and sent to {sent_count} active subscribers!")
            return redirect('dashboard_subscribers')

        selected_ids = request.POST.getlist('selected_subscribers')
        if not selected_ids:
            messages.warning(request, "No subscribers selected.")
            return redirect('dashboard_subscribers')

        selected_subs = EmailSubscriber.objects.filter(id__in=selected_ids)
        count = selected_subs.count()

        if action == 'bulk_delete':
            selected_subs.delete()
            messages.success(request, f"Deleted {count} subscribers.")
            return redirect('dashboard_subscribers')

        elif action == 'bulk_activate':
            selected_subs.update(status='active', verified_at=timezone.now())
            messages.success(request, f"Activated {count} subscribers.")
            return redirect('dashboard_subscribers')

        elif action == 'bulk_export':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="99square_subscribers.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', 'Email', 'Status', 'Verified At', 'Joined Date'])
            for s in selected_subs:
                writer.writerow([str(s.id), s.email, s.status, str(s.verified_at), s.created_at.strftime('%Y-%m-%d')])
            return response

    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = EmailSubscriber.objects.all()
    if q:
        qs = qs.filter(email__icontains=q)
    if status_filter:
        qs = qs.filter(status=status_filter)

    campaigns = EmailCampaign.objects.all()
    properties = Property.objects.filter(status='available')

    context = {
        'subscribers': qs,
        'campaigns': campaigns,
        'properties': properties,
        'q': q,
        'current_status': status_filter,
    }
    return render(request, 'dashboard/subscribers.html', context)


@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_subscriber_delete(request, sub_id):
    if request.method == 'POST':
        sub = get_object_or_404(EmailSubscriber, id=sub_id)
        email = sub.email
        sub.delete()
        AuditLog.objects.create(
            admin_user=request.user,
            action="Subscriber Deleted",
            entity_type="Subscriber",
            entity_id=str(sub_id),
            details=f"Deleted subscriber {email}"
        )
        messages.success(request, f"Subscriber {email} deleted.")
    return redirect('dashboard_subscribers')


# ==========================================
# 7. CHATBOT KNOWLEDGE BASE & FAQS
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_faqs(request):
    """
    Manage FAQs & approved chatbot answers with Add, Edit, Delete.
    """
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_faq':
            q = request.POST.get('question', '').strip()
            a = request.POST.get('answer', '').strip()
            cat = request.POST.get('category', 'general')
            kw = request.POST.get('keywords', '').strip()
            if q and a:
                FAQ.objects.create(question=q, answer=a, category=cat, keywords=kw)
                messages.success(request, "New approved FAQ added for Chatbot and Website!")
        elif action == 'edit_faq':
            faq_id = request.POST.get('faq_id')
            faq = get_object_or_404(FAQ, id=faq_id)
            faq.question = request.POST.get('question', faq.question).strip()
            faq.answer = request.POST.get('answer', faq.answer).strip()
            faq.category = request.POST.get('category', faq.category)
            faq.keywords = request.POST.get('keywords', faq.keywords).strip()
            faq.save()
            messages.success(request, "FAQ updated successfully.")
        elif action == 'delete_faq':
            faq_id = request.POST.get('faq_id')
            FAQ.objects.filter(id=faq_id).delete()
            messages.success(request, "FAQ deleted.")
        return redirect('dashboard_faqs')

    q = request.GET.get('q', '').strip()
    cat_filter = request.GET.get('category', '').strip()

    qs = FAQ.objects.all()
    if q:
        qs = qs.filter(Q(question__icontains=q) | Q(answer__icontains=q) | Q(keywords__icontains=q))
    if cat_filter:
        qs = qs.filter(category=cat_filter)

    return render(request, 'dashboard/faqs.html', {'faqs': qs, 'q': q, 'current_category': cat_filter})


# ==========================================
# 8. ACTIVITY & AUDIT LOGS (DJANGO ADMIN FEATURE)
# ==========================================
@login_required(login_url='/admin/login/')
@user_passes_test(is_staff_check)
def dashboard_activity(request):
    """
    Replicates Django Admin's "Recent Actions" and security audit trail.
    """
    q = request.GET.get('q', '').strip()
    entity_filter = request.GET.get('entity', '').strip()

    qs = AuditLog.objects.all().select_related('admin_user')
    if q:
        qs = qs.filter(Q(action__icontains=q) | Q(details__icontains=q) | Q(entity_id__icontains=q))
    if entity_filter:
        qs = qs.filter(entity_type=entity_filter)

    entities = AuditLog.objects.values_list('entity_type', flat=True).distinct()

    context = {
        'logs': qs[:100],
        'q': q,
        'current_entity': entity_filter,
        'entities': entities,
    }
    return render(request, 'dashboard/activity.html', context)
