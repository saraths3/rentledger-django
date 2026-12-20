from django import forms

from .models import Property


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = (
            "title",
            "image",
            "location",
            "price",
            "bedrooms",
            "bathrooms",
            "area_sqft",
            "description",
        )
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Sunlit Corner Loft",
                    "autofocus": True,
                }
            ),
            "image": forms.FileInput(
                attrs={
                    "accept": "image/*",
                }
            ),
            "location": forms.TextInput(
                attrs={
                    "placeholder": "Kochi, Kerala",
                }
            ),
            "price": forms.NumberInput(
                attrs={
                    "placeholder": "18500",
                    "min": "0",
                    "step": "0.01",
                }
            ),
            "bedrooms": forms.NumberInput(attrs={"min": "0"}),
            "bathrooms": forms.NumberInput(attrs={"min": "1"}),
            "area_sqft": forms.NumberInput(attrs={"min": "100"}),
            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe light, layout, neighborhood, and included amenities.",
                }
            ),
        }
