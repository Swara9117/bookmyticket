from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.db.models import Sum
from django.utils import timezone
from .forms import UserRegistrationForm, UserUpdateForm
from django.shortcuts import render,redirect
from django.contrib.auth import login,authenticate
from django.contrib.auth.decorators import login_required
from movies.models import Movie , Booking, Order
from movies.recommendations import for_home

def home(request):
    movies= Movie.objects.all()
    collections = for_home(request.user if request.user.is_authenticated else None)
    return render(request,'home.html',{'movies':movies, **collections})
def register(request):
    if request.method == 'POST':
        form=UserRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            username=form.cleaned_data.get('username')
            password=form.cleaned_data.get('password1')
            user=authenticate(username=username,password=password)
            login(request,user)
            return redirect('profile')
    else:
        form=UserRegistrationForm()
    return render(request,'users/register.html',{'form':form})

def login_view(request):
    if request.method == 'POST':
        form=AuthenticationForm(request,data=request.POST)
        if form.is_valid():
            user=form.get_user()
            login(request,user)
            return redirect('/')
    else:
        form=AuthenticationForm()
    return render(request,'users/login.html',{'form':form})

@login_required
def profile(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related('movie', 'theater', 'seat', 'order')
        .prefetch_related('order__payments')
        .order_by('-booked_at')
    )
    orders = (
        Order.objects.filter(user=request.user)
        .select_related('movie', 'theater')
        .prefetch_related('payments', 'bookings__seat')
        .order_by('-created_at')
    )
    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        if u_form.is_valid():
            u_form.save()
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)

    now = timezone.now()
    confirmed = bookings.filter(status=Booking.CONFIRMED)
    upcoming_bookings = confirmed.filter(theater__time__gte=now).order_by('theater__time')
    completed_count = confirmed.filter(theater__time__lt=now).count()
    spent = confirmed.aggregate(total=Sum('amount'))['total'] or 0
    stats = {
        'total': confirmed.count(),
        'upcoming': upcoming_bookings.count(),
        'completed': completed_count,
        'spent': spent,
    }

    return render(request, 'users/profile.html', {
        'u_form': u_form,
        'bookings': bookings,
        'orders': orders,
        'upcoming_bookings': upcoming_bookings,
        'stats': stats,
        'recent_bookings': bookings[:5],
    })

@login_required
def reset_password(request):
    if request.method == 'POST':
        form=PasswordChangeForm(user=request.user,data=request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form=PasswordChangeForm(user=request.user)
    return render(request,'users/reset_password.html',{'form':form})