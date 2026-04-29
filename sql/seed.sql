TRUNCATE handymen RESTART IDENTITY CASCADE;

INSERT INTO handymen (name, phone, trade, city, is_available, rating, review_count) VALUES
  ('Sarah', '+15555550100',    'plumber',     'SF', true,  4.9,  89),
  ('Mike',  'MIKE_REAL_NUMBER','plumber',     'SF', true,  4.8, 127),
  ('Tom',   '+15555550102',    'plumber',     'SF', false, 4.7, 200),
  ('Raj',   '+15555550103',    'electrician', 'SF', true,  4.7,  95);
