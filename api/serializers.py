
from rest_framework import serializers
from .models import User,Question,Test,StudentTest

class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id','email', 'username', 'password', 'role','approved')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        if user.role == 'ADMIN':
            user.approved = True
            user.save()
        return user

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = (
            'id',
            'category',
            'questionname',
            'optionA',
            'optionB',
            'optionC',
            'optionD',
            'correctAnswer',
        )

class TestSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(read_only=True, many=True)
    question_ids = serializers.PrimaryKeyRelatedField(
        queryset=Question.objects.all(),
        many=True,
        write_only=True,
        required=False
    )

    class Meta:
        model = Test
        fields = (
            'id',
            'number_of_questions',  # maximum allowed questions
            'admin',
            'duration_minutes',
            'questions',
            'question_ids',
        )

    def create(self, validated_data):
        question_ids = validated_data.pop('question_ids', [])
        admin = self.context['request'].user if 'request' in self.context else None
        if admin:
            validated_data['admin'] = admin

        # Create test with number_of_questions as max allowed
        test = Test.objects.create(**validated_data)

        # Add questions if provided
        if question_ids:
            if len(question_ids) > test.number_of_questions:
                raise serializers.ValidationError({
                    "question_ids": f"You selected {len(question_ids)} questions, "
                                    f"but only {test.number_of_questions} are allowed."
                })
            test.questions.set(question_ids)

        test.save()
        return test

    def update(self, instance, validated_data):
        question_ids = validated_data.pop('question_ids', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if question_ids is not None:
            if len(question_ids) > instance.number_of_questions:
                raise serializers.ValidationError({
                    "question_ids": f"You selected {len(question_ids)} questions, "
                                    f"but only {instance.number_of_questions} are allowed."
                })
            instance.questions.set(question_ids)

        instance.save()
        return instance

    def validate(self, data):
        question_ids = data.get('question_ids', [])
        number_of_questions = data.get('number_of_questions')

        if number_of_questions is not None and len(question_ids) > number_of_questions:
            raise serializers.ValidationError({
                "question_ids": f"You selected {len(question_ids)} questions, "
                                f"but only {number_of_questions} are allowed."
            })

        return data
 # if these are in the same file, you can remove this import


class StudentTestSerializer(serializers.ModelSerializer):
    # Nested read-only details
    student = RegisterSerializer(read_only=True)
    test = TestSerializer(read_only=True)

    # Write-only IDs for creation
    student_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='student',
        write_only=True
    )
    test_id = serializers.PrimaryKeyRelatedField(
        queryset=Test.objects.all(),
        source='test',
        write_only=True
    )

    # Other fields
    answers = serializers.JSONField(required=False)
    score = serializers.IntegerField(read_only=True)
    submitted = serializers.BooleanField(read_only=True)
    start_time = serializers.DateTimeField(read_only=True)
    end_time = serializers.DateTimeField(read_only=True)

    class Meta:
        model = StudentTest
        fields = [
            'id',
            'student',
            'test',
            'student_id',
            'test_id',
            'answers',
            'score',
            'submitted',
            'start_time',
            'end_time',
        ]

    # --- Create: Start a test ---
    def create(self, validated_data):
        student = validated_data['student']
        test = validated_data['test']

        # Validation
        if student.role != 'STUDENT':
            raise serializers.ValidationError("Only students can start tests.")
        if StudentTest.objects.filter(student=student, test=test).exists():
            raise serializers.ValidationError("This student has already started this test.")

        # Create the student test
        student_test = StudentTest.objects.create(**validated_data)
        return student_test

    # --- Update: Submit test answers ---
    def update(self, instance, validated_data):
        answers = validated_data.get('answers', {})

        if instance.submitted:
            raise serializers.ValidationError("This test has already been submitted.")

        instance.answers = answers
        instance.calculate_score()  # method in your model to calculate marks
        instance.submitted = True
        instance.save()
        return instance
