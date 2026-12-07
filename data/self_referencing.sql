-- Person-to-person M:N relationship through a junction table.
CREATE TABLE Person (
  person_id INT PRIMARY KEY,
  name VARCHAR(60) NOT NULL
);

CREATE TABLE Colleague (
  person_id INT NOT NULL,
  colleague_id INT NOT NULL,
  PRIMARY KEY (person_id, colleague_id),
  FOREIGN KEY (person_id) REFERENCES Person(person_id),
  FOREIGN KEY (colleague_id) REFERENCES Person(person_id)
);
