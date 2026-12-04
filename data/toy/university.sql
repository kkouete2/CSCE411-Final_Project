-- Toy schema: university (M:N via Enrollment, 1:N Professor->Course, 1:1 Person->Passport)
CREATE TABLE Student (
  student_id INT PRIMARY KEY,
  name VARCHAR(50) NOT NULL
);

CREATE TABLE Professor (
  prof_id INT PRIMARY KEY,
  name VARCHAR(50) NOT NULL
);

CREATE TABLE Course (
  course_id INT PRIMARY KEY,
  title VARCHAR(80),
  prof_id INT NOT NULL,
  FOREIGN KEY (prof_id) REFERENCES Professor(prof_id)
);

CREATE TABLE Enrollment (
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  PRIMARY KEY (student_id, course_id),
  FOREIGN KEY (student_id) REFERENCES Student(student_id),
  FOREIGN KEY (course_id) REFERENCES Course(course_id)
);

CREATE TABLE Person (
  person_id INT PRIMARY KEY,
  name VARCHAR(50)
);

CREATE TABLE Passport (
  passport_id INT PRIMARY KEY,
  person_id INT UNIQUE,
  FOREIGN KEY (person_id) REFERENCES Person(person_id)
);
