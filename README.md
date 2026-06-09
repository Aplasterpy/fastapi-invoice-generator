# FastAPI Invoice Generator

A RESTful Invoice Management API built with FastAPI, SQLAlchemy, MySQL, and Docker. The application provides a complete invoice management workflow, including customer management, product inventory management, invoice creation, and invoice item tracking.

The system automatically calculates invoice totals, validates customer and product references, and updates product inventory when invoice items are created. The project is containerized using Docker and Docker Compose, making it easy to run consistently across different environments.

## Features

* Customer Management (Create, Read, Update, Delete)
* Product Management (Create, Read, Update, Delete)
* Invoice Management
* Invoice Item Management
* Automatic Invoice Total Calculation
* Automatic Product Stock Updates
* MySQL Database Integration
* SQLAlchemy ORM Relationships
* FastAPI Swagger Documentation
* Dockerized Deployment
* Docker Compose Environment

## Tech Stack

* FastAPI
* SQLAlchemy
* MySQL
* Docker
* Docker Compose
* Pydantic
* Uvicorn
* PyMySQL
