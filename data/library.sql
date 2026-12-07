-- Toy schema: library (M:N via BookAuthor, 1:N Publisher->Book, Member->Loan, 1:1 Member->MemberCard by PK)
CREATE TABLE Author (
  author_id INT PRIMARY KEY,
  name VARCHAR(60) NOT NULL
);

CREATE TABLE Publisher (
  publisher_id INT PRIMARY KEY,
  name VARCHAR(60) NOT NULL
);

CREATE TABLE Book (
  book_id INT PRIMARY KEY,
  catalog_no INT UNIQUE,
  title VARCHAR(100) NOT NULL,
  publisher_id INT REFERENCES Publisher(publisher_id)
);

CREATE TABLE BookAuthor (
  book_id INT NOT NULL,
  author_id INT NOT NULL,
  PRIMARY KEY (book_id, author_id),
  FOREIGN KEY (book_id) REFERENCES Book(book_id),
  FOREIGN KEY (author_id) REFERENCES Author(author_id)
);

CREATE TABLE Member (
  member_id INT PRIMARY KEY,
  name VARCHAR(60) NOT NULL
);

CREATE TABLE MemberCard (
  member_id INT PRIMARY KEY REFERENCES Member(member_id),
  issued DATE
);

CREATE TABLE Loan (
  loan_id INT PRIMARY KEY,
  book_id INT NOT NULL,
  member_id INT NOT NULL,
  FOREIGN KEY (book_id) REFERENCES Book(book_id),
  FOREIGN KEY (member_id) REFERENCES Member(member_id)
);