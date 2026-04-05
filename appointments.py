from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Patient, Appointment
from datetime import date
import re

appointments_bp = Blueprint('appointments', __name__)

@appointments_bp.route('/appointments', methods=['GET'])
@jwt_required()
def get_appointments():
    appointments = Appointment.query.order_by(
        Appointment.date, Appointment.time_slot
    ).all()
    
    return jsonify([{
        'id': a.id,
        'patient_id': a.patient_id,
        'patient_name': a.patient.name,
        'date': a.date.isoformat(),
        'time': a.time_slot,
        'treatment': a.treatment_type,
        'notes': a.notes,
        'status': a.status,
        'created_at': a.created_at.isoformat()
    } for a in appointments])

@appointments_bp.route('/appointments', methods=['POST'])
@jwt_required()
def create_appointment():
    data = request.get_json()

    # Validate required fields
    required = ['date', 'time', 'treatment', 'name', 'email', 'phone']
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({'error': f'Missing fields: {", ".join(missing)}'}), 400

    # Fix #8: Validate time_slot format (HH:MM)
    if not re.match(r'^\d{2}:\d{2}$', data['time']):
        return jsonify({'error': 'time must be in HH:MM format'}), 400

    # Validate date is not in the past
    if date.fromisoformat(data['date']) < date.today():
        return jsonify({'error': 'Cannot book past dates'}), 400

    # Check slot availability BEFORE creating/modifying anything
    existing = Appointment.query.filter_by(
        date=date.fromisoformat(data['date']),
        time_slot=data['time']
    ).first()

    if existing:
        return jsonify({'error': 'Time slot already booked'}), 409

    # Find or create patient
    patient = Patient.query.filter(
        (Patient.email == data['email']) | (Patient.phone == data['phone'])
    ).first()

    if not patient:
        patient = Patient(
            name=data['name'],
            email=data['email'],
            phone=data['phone']
        )
        db.session.add(patient)
        # Fix #4: flush so the DB assigns patient.id before we use it as a FK
        db.session.flush()

    appointment = Appointment(
        patient_id=patient.id,
        date=date.fromisoformat(data['date']),
        time_slot=data['time'],
        treatment_type=data['treatment'],
        notes=data.get('notes', '')
    )

    db.session.add(appointment)
    # Fix #5: increment visits only after all checks pass (slot was free)
    patient.visits += 1
    db.session.commit()

    return jsonify({'message': 'Appointment created', 'id': appointment.id}), 201

VALID_STATUSES = {'pending', 'confirmed', 'completed', 'cancelled'}

def admin_required():
    """Returns an error response if the current user is not an admin, else None."""
    identity = get_jwt_identity()
    if identity.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    return None

@appointments_bp.route('/appointments/<int:apt_id>/status', methods=['PATCH'])
@jwt_required()
def update_status(apt_id):
    err = admin_required()
    if err:
        return err
    apt = Appointment.query.get_or_404(apt_id)
    data = request.get_json()
    new_status = data.get('status')
    if new_status not in VALID_STATUSES:
        return jsonify({'error': f'Invalid status. Must be one of: {", ".join(VALID_STATUSES)}'}), 400
    apt.status = new_status
    db.session.commit()
    return jsonify({'message': 'Status updated', 'status': apt.status})

@appointments_bp.route('/appointments/<int:apt_id>', methods=['DELETE'])
@jwt_required()
def delete_appointment(apt_id):
    err = admin_required()
    if err:
        return err
    apt = Appointment.query.get_or_404(apt_id)
    db.session.delete(apt)
    db.session.commit()
    return jsonify({'message': 'Appointment deleted'})
