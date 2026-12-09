
# Online Retail Data Platform

## Project Overview

This project involves building an end-to-end data engineering platform using an online retail dataset stored in a Supabase PostgreSQL database.

The platform extracts data from the source database, loads it into a PostgreSQL data warehouse, transforms the data using dbt, and produces analytical datasets for business reporting.

## Project Objectives

- Extract data from a PostgreSQL source database.
- Load data into a PostgreSQL data warehouse using Python.
- Implement a staging layer for raw extracted data.
- Build a dimensional data model using fact and dimension tables.
- Transform and test data using dbt.
- Perform SQL-based business analysis.
- Implement logging, incremental loading, and data quality checks.

## Architecture

Source PostgreSQL (Supabase)
        |
        v
Python ETL Pipeline
        |
        v
PostgreSQL Data Warehouse
        |
        v
Staging Schema
        |
        v
dbt Transformations
        |
        v
Analytics Schema
        |
        v
Business Intelligence and SQL Analysis

## Technologies

- Python 3.12
- PostgreSQL
- SQL
- pandas
- SQLAlchemy
- psycopg2
- dbt-postgres
- Git and GitHub

## Project Structure

docs/                 Project documentation
sql/                  SQL scripts
src/                  Python ETL source code
dbt_project/          dbt project
logs/                 Pipeline logs
tests/                Python tests
data/                 Local project data and watermarks
requirements.txt      Python dependencies
.env.example          Environment variable template
.gitignore            Git exclusions

## Data Sources

The source dataset is provided through a Supabase PostgreSQL database.

The source database is read-only. All data transformations and analytical modelling will be performed in the project's own data warehouse.

## Project Status

Project setup and environment configuration are in progress.
