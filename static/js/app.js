/**
 * CareCompanion - Core JavaScript
 * Handles reminder polling, voice alerts, and UI interactions
 */

// ===== REMINDER POLLING SYSTEM =====
let reminderCheckInterval = null;
let lastTriggeredIds = new Set();
let speechSynth = window.speechSynthesis;

function startReminderPolling() {
    // Check every 30 seconds
    checkReminders();
    reminderCheckInterval = setInterval(checkReminders, 30000);
}

function checkReminders() {
    fetch('/api/check_reminders')
        .then(r => r.json())
        .then(reminders => {
            reminders.forEach(rem => {
                if (!lastTriggeredIds.has(rem.id)) {
                    lastTriggeredIds.add(rem.id);
                    showReminderAlert(rem);
                    speakReminder(rem);
                    // Clear from triggered set after 2 minutes
                    setTimeout(() => lastTriggeredIds.delete(rem.id), 120000);
                }
            });
        })
        .catch(err => console.log('Reminder check skipped:', err));
}

function showReminderAlert(reminder) {
    const overlay = document.getElementById('reminderOverlay');
    const title = document.getElementById('reminderAlertTitle');
    const desc = document.getElementById('reminderAlertDesc');
    const icon = document.getElementById('reminderAlertIcon');
    
    if (!overlay) return;
    
    title.textContent = reminder.title;
    desc.textContent = reminder.description || reminder.category_label || 'Time for your reminder!';
    icon.style.background = reminder.color || '#3b82f6';
    
    overlay.style.display = 'flex';
    overlay.classList.add('show');
    
    // Play alert sound using Web Audio API
    playAlertSound();
    
    // Auto-dismiss after 60 seconds
    setTimeout(() => acknowledgeReminder(), 60000);
}

function acknowledgeReminder() {
    const overlay = document.getElementById('reminderOverlay');
    if (overlay) {
        overlay.classList.remove('show');
        setTimeout(() => { overlay.style.display = 'none'; }, 300);
    }
    if (speechSynth) speechSynth.cancel();
}

function speakReminder(reminder) {
    if (!speechSynth) return;
    
    // Format a natural message
    let message = reminder.voice_message;
    if (!message || message.includes('Reminder:')) {
        const timeStr = reminder.formatted_time || '';
        if (reminder.category === 'medicine') {
            message = `Take medicine, its time ${timeStr}`;
        } else {
            message = `It is ${timeStr}, time for ${reminder.title}`;
        }
    }
    
    const msg = new SpeechSynthesisUtterance(message);
    msg.rate = 0.85; // Slightly slower for clarity
    msg.pitch = 1;
    msg.volume = 1;
    speechSynth.speak(msg);
}

function playAlertSound() {
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const notes = [523.25, 659.25, 783.99]; // C5, E5, G5
        notes.forEach((freq, i) => {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.frequency.value = freq;
            osc.type = 'sine';
            gain.gain.setValueAtTime(0.3, ctx.currentTime + i * 0.2);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + i * 0.2 + 0.4);
            osc.start(ctx.currentTime + i * 0.2);
            osc.stop(ctx.currentTime + i * 0.2 + 0.4);
        });
    } catch(e) { /* Audio not supported */ }
}

// ===== PAGE TRANSITIONS =====
document.addEventListener('DOMContentLoaded', () => {
    // Start reminder polling
    startReminderPolling();
    
    // Add entrance animations
    const main = document.querySelector('.main-content');
    if (main) {
        main.style.opacity = '0';
        main.style.transform = 'translateY(10px)';
        requestAnimationFrame(() => {
            main.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
            main.style.opacity = '1';
            main.style.transform = 'translateY(0)';
        });
    }
    
    // Add ripple effect to buttons
    document.querySelectorAll('.action-card, .mood-btn, .btn-play, .emergency-option-btn').forEach(btn => {
        btn.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            ripple.classList.add('ripple');
            const rect = this.getBoundingClientRect();
            ripple.style.left = (e.clientX - rect.left) + 'px';
            ripple.style.top = (e.clientY - rect.top) + 'px';
            this.appendChild(ripple);
            setTimeout(() => ripple.remove(), 600);
        });
    });
});
