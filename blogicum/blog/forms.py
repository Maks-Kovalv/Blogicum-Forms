from django.forms import ModelForm

from .models import Comment, Post, User


class PostForm(ModelForm):
    class Meta:
        model = Post
        fields = ('title', 'text', 'pub_date', 'location', 'category', 'image')


class CommentForm(ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)


class ProfileForm(ModelForm):
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
