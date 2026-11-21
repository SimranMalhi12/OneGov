from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden, FileResponse, Http404
from .models import Document
from .forms import DocumentUploadForm


@login_required
def document_list_view(request):
    doc_type = request.GET.get('type', '')
    documents = Document.objects.filter(citizen=request.user)

    if doc_type:
        documents = documents.filter(document_type=doc_type)

    total_count = documents.count()
    reused_count = sum(doc.reuse_count for doc in documents)
    total_kb = sum(doc.file_size_kb for doc in documents)

    return render(request, 'documents.html', {
        'documents': documents,
        'doc_types': Document.DOCUMENT_TYPE_CHOICES,
        'selected_type': doc_type,
        'total_count': total_count,
        'reused_count': reused_count,
        'total_mb': round(total_kb / 1024, 2),
    })


@login_required
def document_upload_view(request):
    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.citizen = request.user
            document.save()
            messages.success(
                request,
                f"Document '{document.title}' uploaded successfully! It is now stored in your reusable repository and available for all government services."
            )
            return redirect('document_list')
    else:
        form = DocumentUploadForm()

    return render(request, 'document_upload.html', {'form': form})


@login_required
def document_delete_view(request, doc_id):
    document = get_object_or_404(Document, id=doc_id, citizen=request.user)
    if request.method == 'POST':
        title = document.title
        # Delete file from storage
        if document.file:
            document.file.delete(save=False)
        document.delete()
        messages.success(request, f"Document '{title}' was deleted from your repository.")
        return redirect('document_list')
    return render(request, 'document_confirm_delete.html', {'document': document})


@login_required
def document_download_view(request, doc_id):
    document = get_object_or_404(Document, id=doc_id)
    # Check permissions: citizen himself or an administrator
    profile = getattr(request.user, 'citizen_profile', None)
    is_admin = (profile and profile.role == 'ADMIN') or request.user.is_staff or request.user.is_superuser
    if document.citizen != request.user and not is_admin:
        return HttpResponseForbidden("Unauthorized to view or download this document.")

    if not document.file:
        raise Http404("Document file not found.")

    return FileResponse(document.file.open('rb'), content_type='application/octet-stream')
