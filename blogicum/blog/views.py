from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.forms import Form
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods, require_POST

from core.constants import POSTS_BY_PAGE

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Post, User


def published():
    return Q(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def post_cards(posts):
    return posts.select_related(
        'author', 'category', 'location',
    ).annotate(comment_count=Count('comments')).order_by('-pub_date', '-pk')


def paginate(request, posts):
    return Paginator(post_cards(posts), POSTS_BY_PAGE).get_page(
        request.GET.get('page'),
    )


def index(request):
    return render(request, 'blog/index.html', {
        'page_obj': paginate(request, Post.objects.filter(published())),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate(request, category.posts.filter(published())),
    })


def profile(request, username):
    owner = get_object_or_404(User, username=username)
    posts = owner.posts.all()
    if request.user != owner:
        posts = posts.filter(published())
    return render(request, 'blog/profile.html', {
        'profile': owner,
        'page_obj': paginate(request, posts),
    })


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_profile(request):
    data = request.POST if request.method == 'POST' else None
    form = ProfileForm(data, instance=request.user)
    if form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


def visible_post(request, post_id):
    posts = Post.objects.select_related('author', 'category', 'location')
    return get_object_or_404(
        posts.filter(published() | Q(author_id=request.user.pk)), pk=post_id,
    )


def render_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    return render_post(request, visible_post(request, post_id), CommentForm())


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def post_form(request, post_id=None):
    post = None
    if post_id is not None:
        post = get_object_or_404(Post, pk=post_id)
        if post.author_id != request.user.pk:
            return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
    else:
        form = PostForm(instance=post)
    if form.is_valid():
        saved = form.save(commit=False)
        saved.author = request.user
        saved.save()
        if post_id is not None:
            return redirect('blog:post_detail', post_id=saved.pk)
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    return render(
        request, 'blog/create.html', {'form': PostForm(instance=post)},
    )


@login_required
@require_POST
def add_comment(request, post_id):
    post = visible_post(request, post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post(request, post, form)


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    data = request.POST if request.method == 'POST' else None
    form = CommentForm(data, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def delete_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': Form(),
    })
