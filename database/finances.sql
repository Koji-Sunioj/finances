-- Add new schema named "public"
CREATE SCHEMA IF NOT EXISTS "public";
-- Set comment to schema: "public"
COMMENT ON SCHEMA "public" IS 'standard public schema';
-- Create "users" table
CREATE TABLE "public"."users" ("user_id" serial NOT NULL, "username" character varying NULL, "password" character varying NULL, "created" timestamp NULL DEFAULT now(), PRIMARY KEY ("user_id"), CONSTRAINT "unique_user" UNIQUE ("username"));
-- Create "expenditures" table
CREATE TABLE "public"."expenditures" ("expenditure_id" serial NOT NULL, "modified" timestamp NULL DEFAULT now(), "user_id" integer NULL, "name" character varying NULL, "value" numeric NULL, "type" character varying NULL, PRIMARY KEY ("expenditure_id"), CONSTRAINT "expenditures_name_key" UNIQUE ("name"), CONSTRAINT "expenditures_user_id_fkey" FOREIGN KEY ("user_id") REFERENCES "public"."users" ("user_id") ON UPDATE NO ACTION ON DELETE NO ACTION, CONSTRAINT "expenditures_frequency_check" CHECK ((type)::text = ANY ((ARRAY['one-off'::character varying, 'daily'::character varying, 'weekly'::character varying, 'monthly'::character varying, 'contract'::character varying])::text[])));
-- Create "adjustments" table
CREATE TABLE "public"."adjustments" ("adjustment_id" serial NOT NULL, "expenditure_id" integer NULL, "name" character varying NULL, "value" numeric NULL, "start_time" time NULL, "end_time" time NULL, PRIMARY KEY ("adjustment_id"), CONSTRAINT "adjustments_expenditure_id_fkey" FOREIGN KEY ("expenditure_id") REFERENCES "public"."expenditures" ("expenditure_id") ON UPDATE NO ACTION ON DELETE CASCADE);
-- Create "adjustment_days" table
CREATE TABLE "public"."adjustment_days" ("adjustment_id" integer NOT NULL, "week_day" integer NOT NULL, PRIMARY KEY ("adjustment_id", "week_day"), CONSTRAINT "adjustment_days_adjustment_id_fkey" FOREIGN KEY ("adjustment_id") REFERENCES "public"."adjustments" ("adjustment_id") ON UPDATE NO ACTION ON DELETE CASCADE, CONSTRAINT "adjustment_days_week_day_check" CHECK ((week_day >= 0) AND (week_day <= 6)));
-- Create "dailys" table
CREATE TABLE "public"."dailys" ("daily_id" serial NOT NULL, "expenditure_id" integer NULL, "start_date" date NULL, "end_date" date NULL, PRIMARY KEY ("daily_id"), CONSTRAINT "dailys_expenditure_id_fkey" FOREIGN KEY ("expenditure_id") REFERENCES "public"."expenditures" ("expenditure_id") ON UPDATE NO ACTION ON DELETE CASCADE);
-- Create "monthlys" table
CREATE TABLE "public"."monthlys" ("monthly_id" serial NOT NULL, "expenditure_id" integer NULL, "start_month" integer NULL, "start_year" integer NULL, "cycles" integer NULL, PRIMARY KEY ("monthly_id"), CONSTRAINT "monthlys_expenditure_id_fkey" FOREIGN KEY ("expenditure_id") REFERENCES "public"."expenditures" ("expenditure_id") ON UPDATE NO ACTION ON DELETE CASCADE, CONSTRAINT "monthlys_cycles_check" CHECK (cycles > 0), CONSTRAINT "monthlys_start_month_number_check" CHECK ((start_month >= 1) AND (start_month <= 12)), CONSTRAINT "monthlys_start_year_number_check" CHECK ((start_year >= 2026) AND (start_year <= 2030)));
-- Create "monthly_days" table
CREATE TABLE "public"."monthly_days" ("monthly_id" integer NOT NULL, "month_day" integer NOT NULL, PRIMARY KEY ("monthly_id", "month_day"), CONSTRAINT "monthly_days_monthly_id_fkey" FOREIGN KEY ("monthly_id") REFERENCES "public"."monthlys" ("monthly_id") ON UPDATE NO ACTION ON DELETE CASCADE, CONSTRAINT "monthly_days_month_day_check" CHECK ((month_day >= 1) AND (month_day <= 31)));
-- Create "one_offs" table
CREATE TABLE "public"."one_offs" ("one_off_id" serial NOT NULL, "expenditure_id" integer NULL, "occur_date" date NULL, PRIMARY KEY ("one_off_id"), CONSTRAINT "one_offs_expenditure_id_fkey" FOREIGN KEY ("expenditure_id") REFERENCES "public"."expenditures" ("expenditure_id") ON UPDATE NO ACTION ON DELETE CASCADE);
-- Create "shift_templates" table
CREATE TABLE "public"."shift_templates" ("shift_template_id" serial NOT NULL, "expenditure_id" integer NULL, "name" character varying NULL, "start_time" time NULL, "end_time" time NULL, PRIMARY KEY ("shift_template_id"), CONSTRAINT "shift_templates_expenditure_id_fkey" FOREIGN KEY ("expenditure_id") REFERENCES "public"."expenditures" ("expenditure_id") ON UPDATE NO ACTION ON DELETE CASCADE);
-- Create "shifts" table
CREATE TABLE "public"."shifts" ("shift_id" serial NOT NULL, "shift_template_id" integer NULL, "occur_date" date NULL, PRIMARY KEY ("shift_id"), CONSTRAINT "shifts_shift_template_id_fkey" FOREIGN KEY ("shift_template_id") REFERENCES "public"."shift_templates" ("shift_template_id") ON UPDATE NO ACTION ON DELETE CASCADE);
-- Create "weeklys" table
CREATE TABLE "public"."weeklys" ("weekly_id" serial NOT NULL, "expenditure_id" integer NULL, "start_week" integer NULL, "start_year" integer NULL, "cycles" integer NULL, PRIMARY KEY ("weekly_id"), CONSTRAINT "weeklys_expenditure_id_fkey" FOREIGN KEY ("expenditure_id") REFERENCES "public"."expenditures" ("expenditure_id") ON UPDATE NO ACTION ON DELETE CASCADE, CONSTRAINT "weeklys_cycles_check" CHECK (cycles > 0), CONSTRAINT "weeklys_start_week_number_check" CHECK ((start_week > 0) AND (start_week <= 53)), CONSTRAINT "weeklys_start_year_number_check" CHECK ((start_year >= 2026) AND (start_year <= 2030)));
-- Create "weekly_days" table
CREATE TABLE "public"."weekly_days" ("weekly_id" integer NOT NULL, "week_day" integer NOT NULL, PRIMARY KEY ("weekly_id", "week_day"), CONSTRAINT "weekly_days_weekly_id_fkey" FOREIGN KEY ("weekly_id") REFERENCES "public"."weeklys" ("weekly_id") ON UPDATE NO ACTION ON DELETE CASCADE, CONSTRAINT "weekly_days_week_day_check" CHECK ((week_day >= 0) AND (week_day <= 6)));
