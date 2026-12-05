output "vpc_id" {
  value = aws_vpc.inference_vpc.id
}

output "private_subnet_ids" {
  value = aws_subnet.private[*].id
}

output "metrics_archive_bucket" {
  value = aws_s3_bucket.metrics_archive.bucket
}
