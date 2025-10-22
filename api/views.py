
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import User,Question,Test,StudentTest
from .serializers import RegisterSerializer,QuestionSerializer,TestSerializer,StudentTestSerializer
from .permissions import IsAdmin, IsStudent
from rest_framework import status
from random import shuffle



class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer

class StudentDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]
    def get(self, request):
        return Response({"message": f"Welcome student {request.user.username} and id also{request.user.id}"})

class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    def get(self, request):
        return Response({"message": f"Welcome admin {request.user.username} and id also {request.user.id}"})

class ApproveStudentView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    def post(self, request, pk):
        try:
            student = User.objects.get(pk=pk, role='STUDENT')
            student.approved = True
            student.save()
            return Response({"message": f"Student {student.username} approved."})
        except User.DoesNotExist:
            return Response({"error": "Student not found."}, status=404)
        
class ListStudentView(APIView):
    permission_classes=[IsAuthenticated,IsAdmin]
    def get(self,request):
        students=User.objects.all().filter(user.role=='STUDENT')
        serilizer=RegisterSerializer(students)
        return Response(serilizer)
    
class ListStudentView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        # ✅ Correct way to filter only students
        students = User.objects.filter(role='STUDENT')

        # ✅ Pass many=True for multiple objects
        serializer = RegisterSerializer(students, many=True)

        # ✅ Return serialized data
        return Response(serializer.data, status=200)
                                                           
class ListUnapprovedStudentView(APIView):
    permission_classes=[IsAuthenticated,IsAdmin]
    def get(self,request):
        students=User.objects.filter(Approved=False)
        serializer=RegisterSerializer(students, many=True)
        return Response(serializer.data,status=200)

# QUESTION VIEW START HERE

class QuestionList(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, format=None):
        questions = Question.objects.all()
        serializer = QuestionSerializer(questions, many=True)
        return Response(serializer.data)

    def post(self, request, format=None):
        data = request.data

        # Detect if data is a list (multiple questions) or dict (single question)
        many = isinstance(data, list)

        serializer = QuestionSerializer(data=data, many=many)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": f"{'Questions' if many else 'Question'} created successfully",
                 "data": serializer.data},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    
# -----------------------------------------------------------
# 1️⃣ Get / Update / Patch / Delete a Single Question by ID
# -----------------------------------------------------------

class QuestionDetails(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_object(self, pk):
        try:
            return Question.objects.get(pk=pk)
        except Question.DoesNotExist:
            return None  # ✅ No exception, just return None

    def get(self, request, pk, format=None):
        question = self.get_object(pk)
        if question is None:
            return Response(
                {"message": "Question not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = QuestionSerializer(question)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk, format=None):
        question = self.get_object(pk)
        if question is None:
            return Response(
                {"message": "Question not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = QuestionSerializer(question, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "Question updated successfully", "data": serializer.data},
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, format=None):
        question = self.get_object(pk)
        if question is None:
            return Response(
                {"message": "Question not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = QuestionSerializer(question, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "Question partially updated", "data": serializer.data},
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, format=None):
        question = self.get_object(pk)
        if question is None:
            return Response(
                {"message": "Question not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        question.delete()
        return Response(
            {"message": "Question deleted successfully"},
            status=status.HTTP_204_NO_CONTENT
        )

# -----------------------------------------------------------
# 2️⃣ Filter Questions by Category (JAVA / PYTHON / JAVASCRIPT)
# -----------------------------------------------------------
class QuestionByCategoryView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, category, format=None):  # ✅ include `category` parameter
        questions = Question.objects.filter(category__iexact=category)
        if not questions.exists():
            return Response(
                {"message": f"No questions found for category '{category}'"},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = QuestionSerializer(questions, many=True)
        return Response(
            {"message": f"Questions for category '{category}'", "data": serializer.data},
            status=status.HTTP_200_OK
        )



class TestListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        tests = Test.objects.all().order_by('-id')  # reverse order
        serializer = TestSerializer(tests, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TestSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(admin=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class TestDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_object(self, pk):
        try:
            return Test.objects.get(pk=pk)
        except Test.DoesNotExist:
            return None

    def get(self, request, pk):
        test = self.get_object(pk)
        if not test:
            return Response({"message": "Test not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = TestSerializer(test)
        return Response(serializer.data)

    def put(self, request, pk):
        test = self.get_object(pk)
        if not test:
            return Response({"message": "Test not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = TestSerializer(test, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        test = self.get_object(pk)
        if not test:
            return Response({"message": "Test not found"}, status=status.HTTP_404_NOT_FOUND)
        test.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    
# Add question one by one
class AddQuestionToTestView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, test_id, question_id):
        test = Test.objects.get(pk=test_id)
        question = Question.objects.get(pk=question_id)

        # Check if adding this question exceeds the allowed number
        if test.questions.count() >= test.number_of_questions:
            return Response(
                {"error": f"Cannot add more than {test.number_of_questions} questions"},
                status=status.HTTP_400_BAD_REQUEST
            )

        test.questions.add(question)
        test.save()
        serializer = TestSerializer(test)
        return Response(serializer.data)

class AddQuestionsByCategoryView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, test_id):
        category = request.data.get("category")
        count = int(request.data.get("count", 0))

        if count <= 0:
            return Response(
                {"error": "Count must be greater than 0"},
                status=status.HTTP_400_BAD_REQUEST
            )

        test = Test.objects.get(pk=test_id)
        questions = list(Question.objects.filter(category=category))
        shuffle(questions)

        # Check if category has enough questions
        if len(questions) < count:
            return Response(
                {"error": f"Category '{category}' only has {len(questions)} questions, "
                          f"cannot add {count} questions."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Only pick questions that do not exceed test's max allowed
        available_slots = test.number_of_questions - test.questions.count()
        if available_slots <= 0:
            return Response(
                {"error": f"Test already has maximum allowed questions ({test.number_of_questions})"},
                status=status.HTTP_400_BAD_REQUEST
            )

        to_add_count = min(count, available_slots)
        random_questions = questions[:to_add_count]

        test.questions.add(*random_questions)
        test.save()

        serializer = TestSerializer(test)
        return Response(
            {
                "message": f"Added {to_add_count} questions from category '{category}'",
                "test": serializer.data
            }
        )

# ✅ 1. Start Test
class StartTestView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        student_id = request.data.get("student_id")
        test_id = request.data.get("test_id")

        try:
            student = User.objects.get(pk=student_id)
            test = Test.objects.get(pk=test_id)
        except (User.DoesNotExist, Test.DoesNotExist):
            return Response({"error": "Student or Test not found"}, status=404)

        if not student.approved:
            return Response({"error": "Student not approved"}, status=400)

        if StudentTest.objects.filter(student=student, test=test).exists():
            return Response({"error": "You have already started this test."}, status=400)

        student_test = StudentTest.objects.create(student=student, test=test)
        serializer = StudentTestSerializer(student_test)
        return Response(serializer.data, status=201)


# ✅ 2. Submit Test
class SubmitTestView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request, student_test_id):
        try:
            student_test = StudentTest.objects.get(pk=student_test_id)
        except StudentTest.DoesNotExist:
            return Response({"error": "Test not found"}, status=404)

        if student_test.submitted:
            return Response({"error": "Already submitted"}, status=400)

        answers = request.data.get("answers", {})
        student_test.answers = answers
        student_test.calculate_score()

        serializer = StudentTestSerializer(student_test)
        return Response(serializer.data)


# ✅ 3. Get Tests for Student
class StudentTestsView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request, student_id):
        tests = StudentTest.objects.filter(student__id=student_id)
        serializer = StudentTestSerializer(tests, many=True)
        return Response(serializer.data)


# ✅ 4. Get Tests for a Test (Admin)
class TestResultsView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, test_id):
        results = StudentTest.objects.filter(test__id=test_id)
        serializer = StudentTestSerializer(results, many=True)
        return Response(serializer.data)


# ✅ 5. Auto-submit expired tests (Admin)
class AutoSubmitExpiredTestsView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        expired_tests = StudentTest.objects.filter(submitted=False, end_time__lt=timezone.now())
        count = 0
        for st in expired_tests:
            st.calculate_score()
            count += 1
        return Response({"message": f"Auto-submitted {count} expired tests"})


# ✅ 6. Delete Student Test (Admin)
class DeleteStudentTestView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, pk):
        try:
            student_test = StudentTest.objects.get(pk=pk)
            student_test.delete()
            return Response({"message": "Deleted successfully"})
        except StudentTest.DoesNotExist:
            return Response({"error": "Not found"}, status=404)
