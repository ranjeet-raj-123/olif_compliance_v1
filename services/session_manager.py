"""
Session manager for storing and retrieving compliance checklists.
"""
import logging
from typing import Dict, Optional
from datetime import datetime, timedelta
from models.compliance import ComplianceChecklist

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages compliance checklist sessions in memory."""
    
    def __init__(self, session_timeout_hours: int = 24):
        """
        Initialize session manager.
        
        Args:
            session_timeout_hours: Hours after which sessions expire
        """
        self._sessions: Dict[str, ComplianceChecklist] = {}
        self._session_timeout = timedelta(hours=session_timeout_hours)
        logger.info(f"Session manager initialized with {session_timeout_hours}h timeout")
    
    def store_checklist(self, session_id: str, checklist: ComplianceChecklist) -> None:
        """
        Store a compliance checklist in the session.
        
        Args:
            session_id: Unique session identifier
            checklist: Compliance checklist to store
        """
        self._sessions[session_id] = checklist
        logger.info(f"Stored checklist for session: {session_id}")
        
        # Clean up expired sessions
        self._cleanup_expired_sessions()
    
    def get_checklist(self, session_id: str) -> Optional[ComplianceChecklist]:
        """
        Retrieve a compliance checklist by session ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            ComplianceChecklist if found and not expired, None otherwise
        """
        if session_id not in self._sessions:
            logger.warning(f"Session not found: {session_id}")
            return None
        
        checklist = self._sessions[session_id]
        
        # Check if session has expired
        if self._is_session_expired(checklist):
            logger.info(f"Session expired, removing: {session_id}")
            del self._sessions[session_id]
            return None
        
        logger.info(f"Retrieved checklist for session: {session_id}")
        return checklist
    
    def delete_checklist(self, session_id: str) -> bool:
        """
        Delete a compliance checklist session.
        
        Args:
            session_id: Session identifier to delete
            
        Returns:
            True if session was deleted, False if not found
        """
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info(f"Deleted session: {session_id}")
            return True
        else:
            logger.warning(f"Attempted to delete non-existent session: {session_id}")
            return False
    
    def list_sessions(self) -> Dict[str, ComplianceChecklist]:
        """
        List all active (non-expired) sessions.
        
        Returns:
            Dict of session_id -> ComplianceChecklist for active sessions
        """
        # Clean up expired sessions first
        self._cleanup_expired_sessions()
        
        logger.info(f"Listed {len(self._sessions)} active sessions")
        return self._sessions.copy()
    
    def get_session_count(self) -> int:
        """
        Get the number of active sessions.
        
        Returns:
            Number of active sessions
        """
        self._cleanup_expired_sessions()
        return len(self._sessions)
    
    def _is_session_expired(self, checklist: ComplianceChecklist) -> bool:
        """
        Check if a session has expired.
        
        Args:
            checklist: Compliance checklist to check
            
        Returns:
            True if session has expired, False otherwise
        """
        age = datetime.now() - checklist.generated_at
        return age > self._session_timeout
    
    def _cleanup_expired_sessions(self) -> None:
        """Remove expired sessions from memory."""
        expired_sessions = []
        
        for session_id, checklist in self._sessions.items():
            if self._is_session_expired(checklist):
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self._sessions[session_id]
            logger.info(f"Cleaned up expired session: {session_id}")
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
    
    def clear_all_sessions(self) -> int:
        """
        Clear all sessions (useful for testing or maintenance).
        
        Returns:
            Number of sessions that were cleared
        """
        count = len(self._sessions)
        self._sessions.clear()
        logger.info(f"Cleared all {count} sessions")
        return count