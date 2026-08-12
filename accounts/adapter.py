from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def is_auto_signup_allowed(self, request, sociallogin):
        # We allow auto signup if they have chosen a role (stored in the session)
        role = request.session.get('social_signup_role')
        if role in ['client', 'freelancer']:
            return True
        # If no role is selected, we direct them to the social signup page so they can choose a role
        return False

    def save_user(self, request, sociallogin, form=None):
        # Retrieve the user object from super
        user = super().save_user(request, sociallogin, form)
        
        # Determine the role
        if form:
            # The social signup form was submitted
            user.role = form.cleaned_data.get('role', 'client')
        else:
            # Auto-signup flow - role must be in the session
            role = request.session.get('social_signup_role')
            user.role = role if role in ['client', 'freelancer'] else 'client'
        
        # Save the user with the role
        user.save()
        return user
