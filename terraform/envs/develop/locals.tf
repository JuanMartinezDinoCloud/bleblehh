locals {
  region = "us-east-1"
  vpc_id = "vpc-049d1f3a546098d04"
  subnets = [
    "subnet-0e03cad6b05d6d2d9",
    "subnet-00ff03ae4e89c3652",
    "subnet-0945718ee7708864a",
    "subnet-02b50953ba67f7c27",
    "subnet-0fe278a994f80e4be",
    "subnet-0fe5d973d759cfa36",
  ]

  # CIDR blocks for the subnets (for security group rules)
  subnet_cidr_blocks = [
    "10.0.1.0/24",
    "10.0.2.0/24",
    "10.0.3.0/24",
    "10.0.4.0/24",
    "10.0.5.0/24",
    "10.0.6.0/24"
  ]
}