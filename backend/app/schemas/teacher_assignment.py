from pydantic import BaseModel


class TeacherAssignmentCreate(BaseModel):
    teacher_user_id: int
    class_id: int
    discipline_id: int


class TeacherAssignmentOut(BaseModel):
    id: int
    teacher_user_id: int
    class_id: int
    discipline_id: int

    teacher_name: str
    class_name: str
    discipline_name: str

    class Config:
        from_attributes = True
