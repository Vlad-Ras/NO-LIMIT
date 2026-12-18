from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST


def moderator(user):
    return user.is_staff and user.has_perm('siteapp.change_video')


@never_cache
@require_GET
def session(request):
    return JsonResponse(
        {
            'username': request.user.get_username(),
            'moderator': moderator(request.user),
            'csrf': get_token(request),
        }
    )


@require_POST
def authenticate_user(request, signup=False):
    form = (
        UserCreationForm(request.POST) if signup else AuthenticationForm(request, data=request.POST)
    )
    if not form.is_valid():
        return JsonResponse(
            {'error': ' '.join(message for field in form.errors.values() for message in field)},
            status=400,
        )
    login(request, form.save() if signup else form.get_user())
    return JsonResponse({'ok': True})


@require_POST
def sign_out(request):
    logout(request)
    return JsonResponse({'ok': True})
