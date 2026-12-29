'use strict';

/** Controller do relatório financeiro administrativo. */
const ReportModel = require('../models/reportModel');

function createReportController(db) {
  return async function financialReport(req, res) {
    const rows = await ReportModel.financialReportRows(db);
    const coursesById = new Map();
    for (const row of rows) {
      if (!coursesById.has(row.course_id)) {
        coursesById.set(row.course_id, {
          course: row.course_title,
          revenue: 0,
          students: [],
        });
      }
      const courseData = coursesById.get(row.course_id);
      if (row.student_name !== null || row.payment_amount !== null) {
        if (row.payment_status === 'PAID') {
          courseData.revenue += row.payment_amount;
        }
        courseData.students.push({
          student: row.student_name || 'Unknown',
          paid: row.payment_amount || 0,
        });
      }
    }
    res.json([...coursesById.values()]);
  };
}

module.exports = { createReportController };
