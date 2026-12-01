from django.urls import path

from . import insignia, looks, views

urlpatterns = [
    path('profile/<str:user_id>/', views.profile),
    path('rating/fighters/', views.rating_fighters),
    path('rating/squads/', views.rating_squads),
    path('adjustments/', views.adjust_points),
    # персонализация
    path('looks/', looks.personalization),
    path('looks/badges/', looks.set_worn_badges),
    path('looks/unequip/<str:kind>/', looks.unequip),
    path('looks/<int:cosmetic_id>/buy/', looks.buy),
    path('looks/<int:cosmetic_id>/equip/', looks.equip),
    # целина и экс-нашивки
    path('semesters/', insignia.semesters),
    path('semesters/<int:pk>/', insignia.semester_detail),
    path('ex-patches/', insignia.award_ex_patch),
    path('ex-patches/<int:pk>/', insignia.revoke_ex_patch),
]
