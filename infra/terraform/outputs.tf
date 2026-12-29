output "url" {
  description = "Public URL of the service"
  value       = "http://${aws_lb.this.dns_name}"
}

output "ecr_repository_url" {
  description = "Where CI pushes the image"
  value       = aws_ecr_repository.app.repository_url
}
