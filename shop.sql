CREATE TABLE `clients` (
  `cliente_id` int PRIMARY KEY AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `email` varchar(30) NOT NULL,
  `phone_number` varchar(15),
  `created_at` timestamp NOT NULL,
  `modified_at` timestamp NOT NULL
);

CREATE TABLE `bills` (
  `bill_id` int PRIMARY KEY AUTO_INCREMENT,
  `client_id` int NOT NULL,
  `total` int NOT NULL,
  `status` ENUM ('open', 'partial', 'paid', 'closed') NOT NULL DEFAULT 'open',
  `created_at` timestamp NOT NULL,
  `modified_at` timestamp NOT NULL
);

CREATE TABLE `bill_products` (
  `bill_product_id` int PRIMARY KEY AUTO_INCREMENT,
  `product_id` int NOT NULL,
  `bill_id` int NOT NULL,
  `quantity` int NOT NULL
);

CREATE TABLE `products` (
  `product_id` int PRIMARY KEY AUTO_INCREMENT,
  `name` varchar(50) NOT NULL,
  `slug` varchar(50) NOT NULL,
  `description` text,
  `price` double(8,2) NOT NULL,
  `created_at` timestamp NOT NULL,
  `modified_at` timestamp NOT NULL
);

ALTER TABLE `bills` ADD FOREIGN KEY (`client_id`) REFERENCES `clients` (`cliente_id`);

ALTER TABLE `bill_products` ADD FOREIGN KEY (`product_id`) REFERENCES `products` (`product_id`);

ALTER TABLE `bill_products` ADD FOREIGN KEY (`bill_id`) REFERENCES `bills` (`bill_id`);
