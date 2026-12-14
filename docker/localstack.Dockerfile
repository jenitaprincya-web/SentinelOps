FROM localstack/localstack:3.8
COPY docker/localstack/init-aws.sh /etc/localstack/init/ready.d/init-aws.sh
RUN chmod +x /etc/localstack/init/ready.d/init-aws.sh
