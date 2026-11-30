from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone

from .models import Actividad, Asignatura, Estudiante, limpiar_rut, rut_valido

FECHA = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class LoginForm(AuthenticationForm):
    error_messages = {**AuthenticationForm.error_messages, "invalid_login": "RUT o contraseña incorrectos."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "RUT"
        self.fields["username"].max_length = 20  # admite puntos y guion al escribir el RUT
        self.fields["username"].widget.attrs["maxlength"] = 20
        self.fields["username"].widget.attrs.update({"placeholder": "12.345.678-5", "autofocus": True})

    def clean_username(self):
        return limpiar_rut(self.cleaned_data["username"])


class RegistroForm(forms.Form):
    rut = forms.CharField(label="RUT", widget=forms.TextInput(attrs={"placeholder": "12.345.678-5"}))
    nombre = forms.CharField(max_length=100)
    correo = forms.EmailField()
    password = forms.CharField(label="Contraseña (mínimo 6 caracteres)", widget=forms.PasswordInput)

    def clean_rut(self):
        rut = limpiar_rut(self.cleaned_data["rut"])
        if not rut_valido(rut):
            raise forms.ValidationError("El RUT no es válido. Revisa el dígito verificador.")
        if Estudiante.objects.filter(rut=rut).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese RUT.")
        return rut

    def clean_correo(self):
        if Estudiante.objects.filter(correo__iexact=self.cleaned_data["correo"]).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese correo.")
        return self.cleaned_data["correo"]

    def clean_password(self):
        validate_password(self.cleaned_data["password"])
        return self.cleaned_data["password"]


class RecuperarForm(forms.Form):
    correo = forms.EmailField(label="Correo registrado")


class AsignaturaForm(forms.ModelForm):
    class Meta:
        model = Asignatura
        fields = ["nombre"]

    def __init__(self, *args, estudiante, **kwargs):
        super().__init__(*args, **kwargs)
        self.estudiante = estudiante

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if Asignatura.objects.filter(estudiante=self.estudiante, nombre__iexact=nombre).exists():
            raise forms.ValidationError("Esa asignatura ya existe.")
        return nombre


class ActividadForm(forms.ModelForm):
    class Meta:
        model = Actividad
        fields = ["asignatura", "titulo", "tipo", "fecha_vencimiento", "prioridad", "estado", "descripcion"]
        widgets = {"fecha_vencimiento": FECHA, "descripcion": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, estudiante, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["asignatura"].queryset = Asignatura.objects.filter(estudiante=estudiante)
        if not self.instance.pk:  # al registrar, el estado siempre es «Pendiente»
            del self.fields["estado"]

    def clean_fecha_vencimiento(self):
        fecha = self.cleaned_data["fecha_vencimiento"]
        if not self.instance.pk and fecha < timezone.localdate():
            raise forms.ValidationError("La fecha no puede ser anterior a hoy.")
        return fecha


class FiltroForm(forms.Form):
    ESTADOS = [("", "Todas"), ("Pendiente", "Pendientes"), ("Vencida", "Vencidas"), ("Completada", "Completadas")]
    estado = forms.ChoiceField(choices=ESTADOS, required=False)
    asignatura = forms.ModelChoiceField(queryset=Asignatura.objects.none(), required=False, empty_label="Todas")
    desde = forms.DateField(required=False, widget=FECHA)
    hasta = forms.DateField(required=False, widget=FECHA)

    def __init__(self, *args, estudiante, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["asignatura"].queryset = Asignatura.objects.filter(estudiante=estudiante)
