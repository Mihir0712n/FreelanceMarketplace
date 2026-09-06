from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Skill, ClientProfile, FreelancerProfile, FreelancerLanguage, WorkExperience, Education, PayoutMethod


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        (
            "Additional Information",
            {
                "fields": (
                    "role",
                    "phone_number",
                    "profile_picture",
                    "email_verified",
                    "two_factor_enabled",
                )
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            None,
            {
                "fields": (
                    "role",
                    "phone_number",
                    "profile_picture",
                )
            },
        ),
    )


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company_name", "location", "rating", "total_spent")
    search_fields = ("user__username", "company_name", "location")


class FreelancerLanguageInline(admin.TabularInline):
    model = FreelancerLanguage
    extra = 1


class WorkExperienceInline(admin.TabularInline):
    model = WorkExperience
    extra = 1


class EducationInline(admin.TabularInline):
    model = Education
    extra = 1


@admin.register(FreelancerProfile)
class FreelancerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "hourly_rate", "experience_level", "rating", "total_earnings", "onboarding_step", "onboarding_completed")
    search_fields = ("user__username", "title", "skills__name")
    filter_horizontal = ("skills",)
    inlines = [FreelancerLanguageInline, WorkExperienceInline, EducationInline]


@admin.register(PayoutMethod)
class PayoutMethodAdmin(admin.ModelAdmin):
    list_display = ("user", "payout_type", "country", "currency", "status", "created_at")
    search_fields = ("user__username", "bank_name", "paypal_email")
    readonly_fields = ("masked_account_number",)