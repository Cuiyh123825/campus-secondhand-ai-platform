package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.Result;
import com.campusmarket.dto.ReportDtos;
import com.campusmarket.service.ReportService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "举报")
@RestController
@RequestMapping("/api/reports")
public class ReportController {

    private final ReportService reportService;

    public ReportController(ReportService reportService) {
        this.reportService = reportService;
    }

    @Operation(summary = "举报商品或用户")
    @PostMapping
    public Result<ReportDtos.ReportItem> create(
            @Valid @RequestBody ReportDtos.CreateReportRequest request) {
        return Result.ok(reportService.create(request, AuthContext.requireUser()));
    }
}
