from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass


# ==========================================
# 1. МОДЕЛИ ДАННЫХ
# ==========================================

@dataclass(frozen=True)
class Student:
    id: int
    name: str


@dataclass(frozen=True)
class Subject:
    id: int
    title: str


@dataclass(frozen=True)
class Grade:
    student: Student
    subject: Subject
    value: int


# ==========================================
# 2. АБСТРАКЦИИ (ИНТЕРФЕЙСЫ)
# ==========================================

class IGradeRepository(ABC):
    """Абстракция хранилища (журнала)."""
    @abstractmethod
    def add(self, grade: Grade) -> None:
        pass

    @abstractmethod
    def get_by_student(self, student: Student) -> list[Grade]:
        pass

    @abstractmethod
    def get_by_subject(self, subject: Subject) -> list[Grade]:
        pass


class IStatisticsStrategy(ABC):
    """Абстракция алгоритма подсчёта статистики (Паттерн Стратегия)."""
    @abstractmethod
    def calculate(self, grades: list[Grade]) -> float:
        pass

class IStatisticsMean(ABC):
    @abstractmethod
    def get_student_average(self, student: Student) -> float:
        pass

class INotifier(ABC):
    """Абстракция канала уведомлений."""
    @abstractmethod
    def send(self, recipient: Student, message: str) -> None:
        pass


# ==========================================
# 3. КОНКРЕТНЫЕ РЕАЛИЗАЦИИ (ДЕТАЛИ)
# ==========================================

class InMemoryGradeRepository(IGradeRepository):
    """Хранение оценок в оперативной памяти."""
    def __init__(self) -> None:
        self._grades: list[Grade] = []

    def add(self, grade: Grade) -> None:
        self._grades.append(grade)

    def get_by_student(self, student: Student) -> list[Grade]:
        return [g for g in self._grades if g.student.id == student.id]

    def get_by_subject(self, subject: Subject) -> list[Grade]:
        return [g for g in self._grades if g.subject.id == subject.id]


class ArithmeticMeanStrategy(IStatisticsStrategy):
    """Классическое среднее арифметическое."""
    def calculate(self, grades: list[Grade]) -> float:
        if not grades:
            return 0.0
        return sum(g.value for g in grades) / len(grades)


class ConsoleNotifier(INotifier):
    """Вывод уведомлений в консоль."""
    def send(self, recipient: Student, message: str) -> None:
        print(f"[УВЕДОМЛЕНИЕ для {recipient.name}]: {message}")


# ==========================================
# 4. ВЫСОКОУРОВНЕВЫЕ СЕРВИСЫ
# ==========================================

class GradeBookService:
    """Отвечает только за работу с журналом и генерацию события о новой оценке."""
    def __init__(self, repository: IGradeRepository) -> None:
        self._repository = repository
        self._on_grade_added_listeners: list[Callable[[Grade], None]] = []

    def subscribe(self, listener: Callable[[Grade], None]) -> None:
        self._on_grade_added_listeners.append(listener)

    def add_grade(self, student: Student, subject: Subject, value: int) -> None:
        if not (1 <= value <= 5):
            raise ValueError("Оценка должна быть от 1 до 5")
            
        grade = Grade(student=student, subject=subject, value=value)
        self._repository.add(grade)
        
        # Уведомляем всех подписчиков (например, монитор успеваемости)
        for listener in self._on_grade_added_listeners:
            listener(grade)


class StatisticsService(IStatisticsMean):
    """Отвечает только за расчёт показателей на основе переданной стратегии."""
    def __init__(self, repository: IGradeRepository, strategy: IStatisticsStrategy) -> None:
        self._repository = repository
        self._strategy = strategy

    def set_strategy(self, strategy: IStatisticsStrategy) -> None:
        self._strategy = strategy

    def get_student_average(self, student: Student) -> float:
        grades = self._repository.get_by_student(student)
        return self._strategy.calculate(grades)

    def get_subject_average(self, subject: Subject) -> float:
        grades = self._repository.get_by_subject(subject)
        return self._strategy.calculate(grades)


class PerformanceMonitorService:
    """Отвечает только за контроль порога успеваемости и запуск уведомлений."""
    def __init__(
        self,
        stats_service: IStatisticsMean,
        notifiers: list[INotifier],
        threshold: float = 3.5
    ) -> None:
        self._stats_service = stats_service
        self._notifiers = notifiers
        self._threshold = threshold

    def check_student_performance(self, grade: Grade) -> None:
        avg = self._stats_service.get_student_average(grade.student)
        if avg < self._threshold:
            msg = (
                f"Внимание! Средний балл упал до {avg:.2f} "
                f"(ниже порога {self._threshold}) после оценки {grade.value} по предмету «{grade.subject.title}»."
            )
            for notifier in self._notifiers:
                notifier.send(grade.student, msg)


# ==========================================
# 5. СБОРКА И ПРИМЕР ИСПОЛЬЗОВАНИЯ
# ==========================================

if __name__ == "__main__":
    # Инициализация зависимостей (Composition Root)
    repo = InMemoryGradeRepository()
    mean_strategy = ArithmeticMeanStrategy()
    console_notifier = ConsoleNotifier()

    # Инициализация сервисов через абстракции
    grade_book = GradeBookService(repository=repo)
    stats_service = StatisticsService(repository=repo, strategy=mean_strategy)
    monitor = PerformanceMonitorService(
        stats_service=stats_service,
        notifiers=[console_notifier],
        threshold=3.5
    )

    # Связываем журнал и мониторинг через подписку на событие
    grade_book.subscribe(monitor.check_student_performance)

    # Тестовые данные
    ivan = Student(id=1, name="Иван Иванов")
    math = Subject(id=101, title="Математика")
    physics = Subject(id=102, title="Физика")

    # Выставляем оценки
    grade_book.add_grade(ivan, math, 4)      # Средний: 4.00 (ок)
    grade_book.add_grade(ivan, physics, 3)   # Средний: 3.50 (ок, не < 3.5)
    grade_book.add_grade(ivan, math, 2)      # Средний: 3.00 -> сработает уведомление!

    print(f"\nИтоговый средний балл Ивана: {stats_service.get_student_average(ivan):.2f}")
    print(f"Средний балл по Математике: {stats_service.get_subject_average(math):.2f}")
