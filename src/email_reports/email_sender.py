"""
Email sending functionality for market analysis reports
"""

import asyncio
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Optional
from loguru import logger

from ..config import config
from ..database.models import EmailLog, EmailStatus


class EmailSender:
    """Handles email delivery for market analysis reports"""
    
    def __init__(self):
        self.primary_smtp = None
        self.backup_smtp = None
    
    async def send_report_email(
        self,
        html_content: str,
        subject: str,
        recipient_emails: List[str],
        analysis_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Send market analysis report via email"""
        
        start_time = datetime.utcnow()
        
        # Create email log entry
        email_log = EmailLog(
            date=start_time,
            analysis_id=analysis_id,
            recipient_emails=recipient_emails,
            subject=subject,
            status=EmailStatus.PENDING,
            html_size_bytes=len(html_content.encode('utf-8')),
            generation_time_seconds=0.0  # Set by caller
        )
        
        try:
            # Try primary SMTP server
            success = await self._send_via_smtp(
                html_content, 
                subject, 
                recipient_emails,
                use_backup=False
            )
            
            if success:
                email_log.status = EmailStatus.SENT
                email_log.sent_at = datetime.utcnow()
                email_log.smtp_server_used = config.email.smtp_server
                logger.info(f"Email sent successfully to {len(recipient_emails)} recipients")
            else:
                # Try backup SMTP if available
                if config.email.backup_smtp_server:
                    logger.warning("Primary SMTP failed, trying backup server")
                    success = await self._send_via_smtp(
                        html_content,
                        subject,
                        recipient_emails,
                        use_backup=True
                    )
                    
                    if success:
                        email_log.status = EmailStatus.SENT
                        email_log.sent_at = datetime.utcnow()
                        email_log.smtp_server_used = config.email.backup_smtp_server
                        logger.info(f"Email sent via backup SMTP to {len(recipient_emails)} recipients")
                    else:
                        email_log.status = EmailStatus.FAILED
                        email_log.error_message = "Both primary and backup SMTP servers failed"
                        logger.error("Email delivery failed on both primary and backup servers")
                else:
                    email_log.status = EmailStatus.FAILED
                    email_log.error_message = "Primary SMTP server failed, no backup configured"
                    logger.error("Email delivery failed, no backup SMTP configured")
            
            # Calculate send time
            email_log.send_time_seconds = (datetime.utcnow() - start_time).total_seconds()
            email_log.delivery_attempts = 1
            
            return {
                'success': success,
                'email_log': email_log,
                'delivery_time_seconds': email_log.send_time_seconds,
                'recipients_count': len(recipient_emails),
                'smtp_server_used': email_log.smtp_server_used
            }
            
        except Exception as e:
            logger.error(f"Email sending failed with exception: {e}")
            email_log.status = EmailStatus.FAILED
            email_log.error_message = str(e)
            email_log.delivery_attempts = 1
            
            return {
                'success': False,
                'email_log': email_log,
                'error': str(e),
                'delivery_time_seconds': (datetime.utcnow() - start_time).total_seconds(),
                'recipients_count': len(recipient_emails)
            }
    
    async def _send_via_smtp(
        self,
        html_content: str,
        subject: str,
        recipient_emails: List[str],
        use_backup: bool = False
    ) -> bool:
        """Send email via SMTP server"""
        
        try:
            # Get SMTP configuration
            if use_backup and config.email.backup_smtp_server:
                smtp_server = config.email.backup_smtp_server
                smtp_port = config.email.backup_smtp_port or 587
                smtp_username = config.email.backup_smtp_username
                smtp_password = config.email.backup_smtp_password
            else:
                smtp_server = config.email.smtp_server
                smtp_port = config.email.smtp_port
                smtp_username = config.email.smtp_username
                smtp_password = config.email.smtp_password
            
            # Create message
            message = self._create_email_message(
                html_content,
                subject,
                recipient_emails
            )
            
            # Send email in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            success = await loop.run_in_executor(
                None,
                self._send_smtp_blocking,
                message,
                smtp_server,
                smtp_port,
                smtp_username,
                smtp_password,
                recipient_emails
            )
            
            return success
            
        except Exception as e:
            logger.error(f"SMTP sending failed: {e}")
            return False
    
    def _send_smtp_blocking(
        self,
        message: MIMEMultipart,
        smtp_server: str,
        smtp_port: int,
        smtp_username: str,
        smtp_password: str,
        recipient_emails: List[str]
    ) -> bool:
        """Send email via SMTP (blocking operation for thread pool)"""
        
        try:
            # Create SMTP connection
            server = smtplib.SMTP(smtp_server, smtp_port)
            
            # Enable debug if in debug mode
            if config.debug:
                server.set_debuglevel(1)
            
            # Start TLS if enabled
            if config.email.smtp_use_tls:
                server.starttls()
            
            # Login
            server.login(smtp_username, smtp_password)
            
            # Send email
            text = message.as_string()
            server.sendmail(smtp_username, recipient_emails, text)
            
            # Close connection
            server.quit()
            
            logger.debug(f"Email sent successfully via {smtp_server}")
            return True
            
        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {e}")
            return False
        except smtplib.SMTPRecipientsRefused as e:
            logger.error(f"SMTP recipients refused: {e}")
            return False
        except smtplib.SMTPServerDisconnected as e:
            logger.error(f"SMTP server disconnected: {e}")
            return False
        except Exception as e:
            logger.error(f"SMTP sending error: {e}")
            return False
    
    def _create_email_message(
        self,
        html_content: str,
        subject: str,
        recipient_emails: List[str]
    ) -> MIMEMultipart:
        """Create email message with HTML content"""
        
        # Create message
        message = MIMEMultipart('alternative')
        message['Subject'] = subject
        message['From'] = config.email.from_email
        message['To'] = ', '.join(recipient_emails)
        
        # Add headers for better deliverability
        message['X-Priority'] = '3'
        message['X-MSMail-Priority'] = 'Normal'
        message['X-Mailer'] = 'Market Analysis AI System'
        message['Reply-To'] = config.email.from_email
        
        # Create HTML part
        html_part = MIMEText(html_content, 'html', 'utf-8')
        message.attach(html_part)
        
        # Create plain text version as fallback
        text_content = self._html_to_text(html_content)
        text_part = MIMEText(text_content, 'plain', 'utf-8')
        message.attach(text_part)
        
        return message
    
    def _html_to_text(self, html_content: str) -> str:
        """Convert HTML to plain text for email fallback"""
        
        # Simple HTML to text conversion
        # Remove HTML tags and clean up
        import re
        
        # Remove scripts and styles
        text = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Add header
        header = "DAILY MARKET ANALYSIS REPORT\n"
        header += "=" * 40 + "\n\n"
        
        return header + text
    
    async def retry_failed_delivery(
        self,
        email_log: EmailLog,
        html_content: str,
        max_retries: int = 3
    ) -> bool:
        """Retry failed email delivery"""
        
        if email_log.delivery_attempts >= max_retries:
            logger.warning(f"Max retry attempts reached for email log {email_log.id}")
            return False
        
        logger.info(f"Retrying email delivery (attempt {email_log.delivery_attempts + 1})")
        
        try:
            # Update status to retrying
            email_log.status = EmailStatus.RETRYING
            
            # Try sending again
            result = await self.send_report_email(
                html_content,
                email_log.subject,
                email_log.recipient_emails,
                str(email_log.analysis_id)
            )
            
            if result['success']:
                email_log.status = EmailStatus.SENT
                email_log.sent_at = datetime.utcnow()
                email_log.delivery_attempts += 1
                logger.info("Email retry successful")
                return True
            else:
                email_log.status = EmailStatus.FAILED
                email_log.delivery_attempts += 1
                email_log.error_message = result.get('error', 'Retry failed')
                logger.error("Email retry failed")
                return False
                
        except Exception as e:
            logger.error(f"Email retry exception: {e}")
            email_log.status = EmailStatus.FAILED
            email_log.delivery_attempts += 1
            email_log.error_message = str(e)
            return False
    
    async def send_notification_email(
        self,
        subject: str,
        content: str,
        recipient_emails: Optional[List[str]] = None,
        is_error: bool = False
    ) -> bool:
        """Send simple notification email (for system alerts)"""
        
        if recipient_emails is None:
            recipient_emails = config.email.recipient_emails
        
        try:
            # Create simple HTML content
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>{subject}</title>
            </head>
            <body style="font-family: Arial, sans-serif; margin: 20px;">
                <h2 style="color: {'#e74c3c' if is_error else '#3498db'};">{subject}</h2>
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 8px;">
                    <pre style="white-space: pre-wrap; font-family: Arial, sans-serif;">{content}</pre>
                </div>
                <hr>
                <p style="color: #7f8c8d; font-size: 12px;">
                    Sent by Market Analysis AI System | {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
                </p>
            </body>
            </html>
            """
            
            # Send via primary SMTP
            success = await self._send_via_smtp(
                html_content,
                subject,
                recipient_emails,
                use_backup=False
            )
            
            if not success and config.email.backup_smtp_server:
                # Try backup SMTP
                success = await self._send_via_smtp(
                    html_content,
                    subject,
                    recipient_emails,
                    use_backup=True
                )
            
            if success:
                logger.info(f"Notification email sent: {subject}")
            else:
                logger.error(f"Failed to send notification email: {subject}")
            
            return success
            
        except Exception as e:
            logger.error(f"Notification email failed: {e}")
            return False
    
    async def test_email_configuration(self) -> Dict[str, Any]:
        """Test email configuration and connectivity"""
        
        results = {
            'primary_smtp': {'available': False, 'error': None},
            'backup_smtp': {'available': False, 'error': None}
        }
        
        # Test primary SMTP
        try:
            test_subject = "Market Analysis System - Configuration Test"
            test_content = "This is a test email to verify SMTP configuration."
            
            success = await self._send_via_smtp(
                f"<html><body><p>{test_content}</p></body></html>",
                test_subject,
                [config.email.from_email],  # Send to self
                use_backup=False
            )
            
            results['primary_smtp']['available'] = success
            if not success:
                results['primary_smtp']['error'] = "SMTP connection failed"
                
        except Exception as e:
            results['primary_smtp']['error'] = str(e)
        
        # Test backup SMTP if configured
        if config.email.backup_smtp_server:
            try:
                success = await self._send_via_smtp(
                    f"<html><body><p>{test_content}</p></body></html>",
                    test_subject + " (Backup)",
                    [config.email.from_email],
                    use_backup=True
                )
                
                results['backup_smtp']['available'] = success
                if not success:
                    results['backup_smtp']['error'] = "Backup SMTP connection failed"
                    
            except Exception as e:
                results['backup_smtp']['error'] = str(e)
        
        return results