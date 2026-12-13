INSERT INTO departments(name) VALUES ('Billing Team'),('Technical Support'),('Account Team'),('General Support'),('Human Supervisor') ON CONFLICT DO NOTHING;
