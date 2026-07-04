from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve as serve_media

from shop.admin import jalaram_admin

urlpatterns = [
    path('admin/', jalaram_admin.urls),
    path('', include('shop.urls')),
]

# Serve uploaded media (product images/videos) when Cloudinary is not used.
# In production this serves from the app container: files survive until the
# next deploy (Railway's disk is ephemeral) — set CLOUDINARY_URL for durable
# storage. Without this route, non-Cloudinary uploads 404 when DEBUG is off.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve_media, {'document_root': settings.MEDIA_ROOT}),
    ]
