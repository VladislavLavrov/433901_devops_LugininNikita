FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS base

WORKDIR /app

FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build

COPY . /src

WORKDIR /src

RUN dotnet restore

FROM build AS publish

RUN dotnet publish "./Calculator.csproj" -c Release -o /app/publish --no-restore -m:1

FROM base AS final

WORKDIR /app

COPY --from=publish /app/publish ./

ENTRYPOINT ["dotnet", "Calculator.dll"]