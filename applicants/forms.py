from django import forms
from .models import Application, Document, Speciality

class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = [
            'last_name', 'first_name', 'middle_name',
            'birth_date', 'gender',
            'phone', 'email',
            'passport_series', 'passport_number', 'passport_issued_by', 'passport_issued_date',
            'address', 'city',
            'education_document', 'document_number', 'graduation_year', 'school_name',
            'speciality', 'funding_type',
            'math_score', 'russian_score', 'physics_score', 'informatics_score', 'chemistry_score',
            'has_medal', 'is_orphan', 'is_disabled', 'is_priority',
            'applicant_comment'
        ]
        widgets = {
            'birth_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'passport_issued_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'applicant_comment': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Дополнительная информация для приемной комиссии'}),
            'address': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'school_name': forms.TextInput(attrs={'class': 'form-control'}),
            'graduation_year': forms.NumberInput(attrs={'class': 'form-control', 'min': 2000, 'max': 2026}),
            'document_number': forms.TextInput(attrs={'class': 'form-control'}),
            'passport_series': forms.TextInput(attrs={'class': 'form-control', 'maxlength': '4', 'placeholder': '4 цифры'}),
            'passport_number': forms.TextInput(attrs={'class': 'form-control', 'maxlength': '6', 'placeholder': '6 цифр'}),
            'passport_issued_by': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if not isinstance(field.widget, (forms.CheckboxInput, forms.RadioSelect)):
                if 'class' not in field.widget.attrs:
                    field.widget.attrs['class'] = 'form-control'
        
        self.fields['speciality'].queryset = Speciality.objects.filter(is_active=True)
        self.fields['speciality'].empty_label = 'Выберите специальность'
        
        for field_name in ['math_score', 'russian_score', 'physics_score', 'informatics_score', 'chemistry_score']:
            if field_name in self.fields:
                self.fields[field_name].widget.attrs.update({
                    'min': 0,
                    'max': 100,
                    'placeholder': '0-100'
                })
    
    def clean(self):
        cleaned_data = super().clean()
        
        birth_date = cleaned_data.get('birth_date')
        if birth_date:
            from datetime import date
            today = date.today()
            age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
            if age < 14:
                self.add_error('birth_date', 'Минимальный возраст для поступления — 14 лет')
        
        for field_name in ['math_score', 'russian_score', 'physics_score', 'informatics_score', 'chemistry_score']:
            score = cleaned_data.get(field_name)
            if score is not None and (score < 0 or score > 100):
                self.add_error(field_name, 'Балл должен быть в диапазоне от 0 до 100')
        
        math_score = cleaned_data.get('math_score')
        russian_score = cleaned_data.get('russian_score')
        if math_score is None or math_score == 0:
            self.add_error('math_score', 'Балл по математике обязателен')
        if russian_score is None or russian_score == 0:
            self.add_error('russian_score', 'Балл по русскому языку обязателен')
        
        return cleaned_data

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['document_type', 'file', 'is_verified']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'is_verified': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].widget.attrs['class'] = 'form-control'

class ApplicationReviewForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['status', 'admin_comment']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'admin_comment': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Комментарий для абитуриента'}),
        }

class SpecialityForm(forms.ModelForm):
    class Meta:
        model = Speciality
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Например: 09.03.01'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'tuition_fee': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'duration_years': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'budget_places': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'contract_places': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }