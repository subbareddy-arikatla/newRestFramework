from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.conf import settings  # ✅ import this
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
import json

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('role', 'ADMIN')
        extra_fields.setdefault('approved', True)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('STUDENT', 'Student'),
    )

    email = models.EmailField(unique=True)
    username = models.CharField(max_length=50)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES,default='STUDENT')
    approved = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'role']

    objects = UserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"

class Question(models.Model):
    CATEGORY_CHOICES = (
        ('JAVA', 'Java'),
        ('PYTHON', 'Python'),
        ('JAVASCRIPT', 'Javascript'),
    )

    CORRECT_ANSWER = (
        ('OPTION A', 'Option A'),
        ('OPTION B', 'Option B'),
        ('OPTION C', 'Option C'),
        ('OPTION D', 'Option D'),
    )

    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='JAVA')
    questionname = models.TextField()
    optionA = models.CharField(max_length=250)
    optionB = models.CharField(max_length=250)
    optionC = models.CharField(max_length=250)
    optionD = models.CharField(max_length=250)
    correctAnswer = models.CharField(max_length=10, choices=CORRECT_ANSWER, default='OPTION A')

    def __str__(self):
        return f"{self.questionname[:50]}..."

class Test(models.Model):
    number_of_questions = models.PositiveIntegerField(default=0)
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # ✅ correct way
        on_delete=models.CASCADE,
        related_name='created_tests'
    )
    duration_minutes = models.PositiveIntegerField(default=30)
    questions = models.ManyToManyField('Question', related_name='tests')

    def __str__(self):
        return f"Test by {self.admin.username} - {self.number_of_questions} questions"



class StudentTest(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_tests'
    )
    test = models.ForeignKey(
        'Test',
        on_delete=models.CASCADE,
        related_name='student_attempts'
    )

    # Store answers as a dict: {question_id: "OPTION A"}
    answers = models.JSONField(default=dict, blank=True)

    score = models.PositiveIntegerField(default=0)
    submitted = models.BooleanField(default=False)
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.username} - {self.test.id} - Score: {self.score}"

    def clean(self):
        # ensure only students can take tests
        if self.student.role != 'STUDENT':
            raise ValidationError("Only students can take tests.")

    def save(self, *args, **kwargs):
        # automatically calculate end_time if not set
        if not self.end_time and self.test.duration_minutes:
            self.end_time = self.start_time + timezone.timedelta(
                minutes=self.test.duration_minutes
            )
        super().save(*args, **kwargs)

    # helper to calculate score on submission
    def calculate_score(self):
        correct = 0
        for q in self.test.questions.all():
            given = self.answers.get(str(q.id)) or self.answers.get(int(q.id))
            if given and given.upper() == q.correctAnswer.upper():
                correct += 1
        self.score = correct
        self.submitted = True
        self.save()
        return correct
