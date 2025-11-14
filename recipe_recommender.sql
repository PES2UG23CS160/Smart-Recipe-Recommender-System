-- ========================================
-- RESET DATABASE
-- ========================================
DROP DATABASE IF EXISTS recipe_recommender;
CREATE DATABASE recipe_recommender;
USE recipe_recommender;

-- ========================================
-- USERS TABLE (Login System)
-- ========================================
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL
);

-- ========================================
-- RECIPES TABLE
-- ========================================
CREATE TABLE recipes (
    recipe_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    type ENUM('Veg','Non-Veg'),
    difficulty ENUM('Easy','Medium','Hard'),
    time_required INT,
    steps TEXT
);

-- ========================================
-- INGREDIENTS TABLE
-- ========================================
CREATE TABLE ingredients (
    ingredient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) UNIQUE
);

-- ========================================
-- RECIPE_INGREDIENTS TABLE
-- ========================================
CREATE TABLE recipe_ingredients (
    recipe_id INT,
    ingredient_id INT,
    FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id) ON DELETE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id) ON DELETE CASCADE
);

-- ========================================
-- REVIEWS TABLE
-- ========================================
CREATE TABLE reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    recipe_id INT,
    rating INT CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id) ON DELETE CASCADE
);

-- ========================================
-- TRIGGER LOG TABLE
-- ========================================
CREATE TABLE review_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    review_id INT,
    log_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- SAMPLE RECIPES
-- ========================================
INSERT INTO recipes (name, type, difficulty, time_required, steps)
VALUES
('Paneer Butter Masala', 'Veg', 'Medium', 30, 'Make gravy and add paneer.'),
('Chicken Curry', 'Non-Veg', 'Hard', 45, 'Cook chicken with masala.'),
('Veg Fried Rice', 'Veg', 'Easy', 20, 'Mix fried vegetables with rice.'),
('Egg Curry', 'Non-Veg', 'Easy', 25, 'Add boiled eggs to gravy.');

-- ========================================
-- SAMPLE INGREDIENTS
-- ========================================
INSERT IGNORE INTO ingredients (name) VALUES
('paneer'), ('butter'), ('tomato'), ('onion'), ('spices'),
('chicken'), ('garam masala'), ('oil'), ('rice'), ('carrot'),
('beans'), ('soya sauce'), ('egg'), ('cream'), ('peas');

-- ========================================
-- LINK RECIPES → INGREDIENTS
-- ========================================
INSERT INTO recipe_ingredients (recipe_id, ingredient_id) VALUES
(1,1),(1,2),(1,3),(1,4),(1,5),
(2,6),(2,4),(2,3),(2,7),(2,8),
(3,9),(3,10),(3,11),(3,12),(3,8),
(4,13),(4,4),(4,3),(4,5),(4,8);

-- ========================================
-- FUNCTION: Average rating
-- ========================================
DELIMITER //
CREATE FUNCTION get_average_rating(rid INT)
RETURNS DECIMAL(3,2)
DETERMINISTIC
BEGIN
  DECLARE avg_rating DECIMAL(3,2);
  SELECT AVG(rating) INTO avg_rating FROM reviews WHERE recipe_id = rid;
  RETURN IFNULL(avg_rating, 0);
END;
//
DELIMITER ;

-- ========================================
-- PROCEDURE: ADD REVIEW (NO AUTO USER CREATION)
-- ========================================
DELIMITER //
CREATE PROCEDURE add_review(
    IN uname VARCHAR(50),
    IN rid INT,
    IN rate INT,
    IN comm TEXT
)
BEGIN
    DECLARE uid INT;

    SELECT user_id INTO uid FROM users WHERE username = uname;

    IF uid IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'User must login or register first.';
    END IF;

    INSERT INTO reviews(user_id, recipe_id, rating, comment)
    VALUES (uid, rid, rate, comm);
END;
//
DELIMITER ;

-- ========================================
-- TRIGGER: Log review insert
-- ========================================
DELIMITER //
CREATE TRIGGER after_review_insert
AFTER INSERT ON reviews
FOR EACH ROW
BEGIN
    INSERT INTO review_log (review_id, log_message)
    VALUES (NEW.review_id, CONCAT('New review added for recipe ID ', NEW.recipe_id));
END;
//
DELIMITER ;
