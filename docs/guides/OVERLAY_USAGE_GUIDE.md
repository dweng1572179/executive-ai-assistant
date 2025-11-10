# 🎯 Executive AI Overlay - Quick Start Guide

## **What Is It?**

A **tiny floating button** that expands into a full-featured email management panel. Work from anywhere - YouTube, Zoom, browsing - without ever opening the main app.

---

## **How to Use**

### **Step 1: See the Floating Button**
- **Location**: Top-right corner of your screen
- **Looks Like**: Purple gradient circle (60px) with sparkle icon ✨
- **Badge**: Shows number of priority emails (red badge)
- **Pulse**: Red pulse animation if urgent emails

### **Step 2: Expand the Panel**
- **Click** the floating button
- **Or hover** over it for 1 second
- Panel slides in from right (500px wide)
- Shows all your priority emails

### **Step 3: Take Action on Emails**
1. **Hover over any email card**
2. **See 3 buttons appear**:
   - 🪄 **AI Reply** - Generate smart reply with AI
   - 📦 **Archive** - Archive email (one click)
   - 🗑️ **Delete** - Delete email (one click)
3. **Click the action you want**
4. **Done!** - Email handled in 2 seconds

### **Step 4: Use AI Chat** (Bottom Section)
1. **Type your command**: "Reply to CEO", "Archive all from yesterday", "Schedule meeting tomorrow at 3pm"
2. **Press Enter** or click send button →
3. **Watch AI work**: Dots animate while thinking
4. **Get result**: AI executes your command

---

## **Common Commands**

### **Email Management**
```
"What are my top 3 priority emails?"
"Reply to the CEO email"
"Archive all emails from noreply@reports.com"
"Delete the spam emails"
"Show me urgent emails only"
```

### **Meeting Scheduling**
```
"Schedule meeting with john@company.com tomorrow at 3pm"
"Add a 30min meeting with the team on Friday at 2pm"
"Create a Google Meet link for my next meeting"
```

### **Email Drafting**
```
"Draft a reply to the meeting request"
"Write a professional email to decline the invitation"
"Compose a follow-up email to the client"
```

---

## **Keyboard Shortcuts**

| Action | Shortcut |
|--------|----------|
| **Expand Overlay** | Click floating button |
| **Collapse Overlay** | Press `Escape` or click `→` button |
| **Send Chat Message** | Press `Enter` |
| **New Line in Chat** | `Shift + Enter` |
| **Hide Dashboard** | `Cmd/Ctrl + H` |

---

## **Features**

### ✅ **Works Everywhere**
- **YouTube**: Watch videos while managing emails
- **Zoom**: Handle urgent emails during meetings (muted!)
- **Browser**: Research while triaging inbox
- **Any App**: Overlay floats above everything

### ✅ **AI-Powered**
- **Smart Replies**: AI drafts personalized emails in your tone
- **Natural Language**: Just type what you want in plain English
- **Context-Aware**: AI knows your email history and patterns
- **Meeting Detection**: Auto-suggests calendar events from emails

### ✅ **Real-Time**
- **Instant Updates**: New emails appear immediately
- **Socket.IO**: Synced with main dashboard in real-time
- **Live Badge**: Count updates as emails arrive
- **No Refresh**: Everything updates automatically

### ✅ **Non-Distracting**
- **Tiny Button**: Only 60px × 60px when collapsed
- **No Pop-ups**: Expands on-demand, never interrupts
- **Smooth Animations**: Professional spring transitions
- **Always on Top**: But doesn't block your work

---

## **Tips & Tricks**

### **Tip 1: Quick Triage**
Hover over floating button → See urgent count → Expand → Archive/Delete in 5 seconds

### **Tip 2: Batch Actions**
Use chat: "Archive all emails from yesterday" → AI handles bulk operations

### **Tip 3: Voice-Like Commands**
Be natural: "Hey, can you reply to that CEO email and say I'll join the meeting?" → AI understands

### **Tip 4: Meeting Scheduling**
Email mentions meeting? Type: "Schedule this" → AI extracts time/attendees → Creates calendar event

### **Tip 5: Stay Focused**
Leave overlay expanded on second monitor → Glance at emails without switching windows

---

## **Troubleshooting**

### **"I don't see the floating button"**
1. Check if Dashboard is visible (overlay auto-hides when dashboard is open)
2. Minimize or hide Dashboard window (`Cmd+H`)
3. Wait 2 seconds for overlay to appear

### **"Badge count is wrong"**
1. Overlay auto-refreshes every 30 seconds
2. Force refresh: Collapse and re-expand overlay
3. Or reload app: `Cmd+R` in Electron window

### **"AI chat isn't working"**
1. Check backend is running: `curl http://localhost:5002/api/health`
2. Check JWT token: Should see "✅ [AuthGate] Authentication ready" in console
3. Try simple command first: "What are my emails?"

### **"Reply modal won't open"**
1. Click "AI Reply" button again
2. Check console for errors (`Cmd+Option+I`)
3. Reload overlay: Collapse → Wait → Expand

### **"Overlay is blocking my work"**
1. Overlay is only 500px wide (right side)
2. Move your work to left side of screen
3. Or collapse overlay when not needed (press `Escape`)

---

## **Best Practices**

### **For Power Users**
- **Keep expanded** on second monitor
- **Use chat commands** for speed
- **Archive aggressively** - let AI filter

### **For Executives**
- **Check badge count** throughout day
- **Use "AI Reply"** for all responses
- **Let AI schedule meetings** via chat

### **For Busy Professionals**
- **Expand during breaks** (coffee, lunch)
- **Quick triage** in 2-minute blocks
- **Batch actions** at end of day

---

## **What's Next?**

### **Coming Soon**
- 🎤 **Voice Commands**: "Hey Assistant, reply to CEO"
- ⌨️ **Keyboard Navigation**: Arrow keys to browse emails
- 📱 **Mobile Support**: Overlay on phone/tablet
- 🌙 **Dark Mode**: Auto-switch with system
- 🎨 **Themes**: Customize colors/layout
- 🔔 **Smart Notifications**: Only urgent emails notify

### **Give Feedback**
- Report bugs: [GitHub Issues](https://github.com/anthropics/claude-code/issues)
- Request features: Comment in `NEW_OVERLAY_COMPLETE.md`
- Share your workflow: We'd love to hear how you use it!

---

## **Quick Reference Card**

```
┌────────────────────────────────────────────┐
│ EXECUTIVE AI OVERLAY - CHEAT SHEET        │
├────────────────────────────────────────────┤
│ FLOATING BUTTON: Top-right corner         │
│ EXPAND: Click or hover                     │
│ COLLAPSE: Press Escape or click →         │
├────────────────────────────────────────────┤
│ EMAIL ACTIONS (hover):                     │
│   🪄 AI Reply - Smart draft                │
│   📦 Archive - One-click archive           │
│   🗑️ Delete - One-click delete             │
├────────────────────────────────────────────┤
│ AI CHAT COMMANDS:                          │
│   "Reply to [person]"                      │
│   "Archive all from [sender]"              │
│   "Schedule meeting [when]"                │
│   "What are my priority emails?"           │
├────────────────────────────────────────────┤
│ KEYBOARD:                                  │
│   Enter - Send chat message                │
│   Escape - Collapse overlay                │
│   Cmd+H - Hide dashboard (show overlay)    │
└────────────────────────────────────────────┘
```

---

**Happy emailing! 📧✨**

*Your inbox is now under control - from anywhere, anytime.*
