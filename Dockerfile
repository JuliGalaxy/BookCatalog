FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /build
COPY pom.xml ./
COPY src/ ./src/
RUN mvn --batch-mode --no-transfer-progress clean package

FROM eclipse-temurin:17-jre AS runtime
WORKDIR /app
COPY --from=build /build/target/book-catalog-1.0.0.jar /app/book-catalog.jar
USER 10001:10001
ENTRYPOINT ["java", "-Dfile.encoding=UTF-8", "-jar", "/app/book-catalog.jar"]
