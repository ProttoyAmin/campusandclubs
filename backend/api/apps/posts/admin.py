from django.contrib import admin

from apps.posts.models import Post, PostShare, PostStats

admin.site.register(Post)
admin.site.register(PostStats)
admin.site.register(PostShare)
