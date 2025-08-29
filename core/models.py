from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q, CheckConstraint
import uuid

class Group(models.Model):
    name = models.CharField(max_length=100)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_groups')
    members = models.ManyToManyField(User, related_name='chat_groups')

    def __str__(self):
        return self.name

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages', null=True, blank=True)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    content = models.TextField(blank=True)
    file = models.FileField(upload_to='chat_files/', null=True, blank=True)
    share_token = models.UUIDField(null=True, blank=True, unique=True, db_index=True)
    read_by = models.ManyToManyField(User, related_name='read_messages', blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']
        constraints = [
            CheckConstraint(
                check=(Q(recipient__isnull=False) & Q(group__isnull=True)) | 
                      (Q(recipient__isnull=True) & Q(group__isnull=False)),
                name='message_has_one_target'
            ),
            CheckConstraint(
                check=~Q(content__exact='', file__exact=''),
                name='message_is_not_empty'
            ),
        ]

    def __str__(self):
        if self.recipient:
            return f"{self.sender} to {self.recipient}: {self.content}"
        elif self.group:
            return f"{self.sender} in {self.group}: {self.content}"
        return "Invalid Message"